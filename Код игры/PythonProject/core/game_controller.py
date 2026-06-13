from entities.match_settings import MatchSettings
from entities.board import Board
from entities.ship import create_ship_by_name
from systems.economy import EconomyManager
from systems.ability_manager import AbilityManager
from network.connection import NetworkConnection
from network.parser import NetworkParser
from systems.event_manager import EventManager
from systems.profile_manager import ProfileManager
from ability_strategies import StrategyFactory, VeilStrategy
from enums import GameState, ShotResult, PacketType, AbilityType
from utils import log_game
import time


class GameController:
    def __init__(self, is_server=False, ip_address='127.0.0.1', port=5555, music_manager=None, custom_settings=None):
        self.is_server = is_server
        self.music_manager = music_manager

        self.profile_mgr = ProfileManager()
        self.my_profile = self.profile_mgr.data
        self.enemy_profile = {"nickname": "Неизвестный оппонент", "avatar": "1.png", "matches_played": 0, "wins": 0}

        self.state = GameState.LOBBY.value

        self.network = NetworkConnection(port=port)
        self.parser = NetworkParser(self)

        if custom_settings:
            self.settings = MatchSettings(board_size=custom_settings["board_size"])
        else:
            self.settings = MatchSettings()

        self._init_systems()
        self.event_manager = EventManager(self)

        self.i_am_ready = False
        self.enemy_ready = False
        self.my_turn = is_server

        self.chat_messages = []
        self.chat_input_text = ""
        self.chat_active = False


        self.active_strategy = None

        if self.is_server:
            self.network.start_server()
        else:
            self.network.connect_to_server(host=ip_address)
            self.network.send_data({"type": PacketType.CONNECT_SYNC.value})
            self.network.send_data({"type": PacketType.PROFILE_SYNC.value, "profile": self.my_profile})

        if self.music_manager:
            self.music_manager.switch_state(self.state)

        self.turn_start_time = None

    def _init_systems(self):
        self.my_board = Board(self.settings.board_size)
        self.enemy_board = Board(self.settings.board_size)
        self.economy = EconomyManager(self.settings)
        self.ability_manager = AbilityManager()

        self.placement_index = 0
        self.placement_horizontal = True

    def send_lobby_rules(self):
        self.network.send_data({
            "type": PacketType.LOBBY_RULES.value,
            "data": self.settings.to_dict()
        })
        self.network.send_data({"type": PacketType.PROFILE_SYNC.value, "profile": self.my_profile})
        self.state = GameState.PLACEMENT.value
        log_game.info("Оппонент подключился! Разблокировка доски.")

    def apply_lobby_rules(self, rules_data):
        self.settings = MatchSettings.from_dict(rules_data)
        self._init_systems()
        self.state = GameState.PLACEMENT.value
        log_game.info("Настройки от хоста получены и применены.")

    def handle_enemy_ready(self):
        self.enemy_ready = True
        self._check_start_game()

    def handle_profile_sync(self, profile_data):
        if profile_data:
            self.enemy_profile = profile_data
            log_game.info(f"Враг загружен: {self.enemy_profile['nickname']}")

    def handle_incoming_shot(self, x, y, is_salvo):
        result = self.my_board.register_shot(x, y)

        if result == ShotResult.MINE.value:
            self.chat_messages.append({"sender": "СИСТЕМА", "text": "ПОДРЫВ МИНЫ! Урон по зоне 3х3!", "sticker": None})
            self.network.send_data(
                {"type": PacketType.SHOT_RESULT.value, "x": x, "y": y, "result": ShotResult.MINE.value})

            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    tx, ty = x + dx, y + dy
                    if 0 <= tx < self.settings.board_size and 0 <= ty < self.settings.board_size:
                        if tx == x and ty == y: continue
                        ship = self.my_board.get_ship_at(tx, ty)
                        if ship and not ship.is_sunk:
                            sub_res = self.my_board.register_shot(tx, ty)
                            self.network.send_data(
                                {"type": PacketType.SHOT_RESULT.value, "x": tx, "y": ty, "result": sub_res})


            self._check_game_over()
            return

        self.network.send_data({"type": PacketType.SHOT_RESULT.value, "x": x, "y": y, "result": result})


        self._check_game_over()

    def handle_shot_result(self, x, y, result):
        if result == "ARMOR_HIT":
            result = "HIT"
        self.enemy_board.shots[(x, y)] = result
        self.economy.process_shot_result(result)

        if result in [ShotResult.HIT.value, ShotResult.ARMOR_HIT.value, ShotResult.SUNK.value]:
            self.enemy_board.grid[y][x] = 1


        sunk_count = list(self.enemy_board.shots.values()).count(ShotResult.SUNK.value)
        total_ships = len(self.settings.ships_to_place)

        if sunk_count >= total_ships:
            self.state = "GAME_OVER"
            self.is_winner = True
            self.chat_messages.append(
                {"sender": "СИСТЕМА", "text": "Все корабли врага уничтожены! ПОБЕДА!", "sticker": None})
            return


        if self.ability_manager.active_ability == AbilityType.SALVO.value:
            self.ability_manager.salvo_shots_left -= 1
            if self.ability_manager.salvo_shots_left <= 0:
                self.ability_manager.clear_active_ability()
                self.active_strategy = None

                if result in [ShotResult.MISS.value, ShotResult.ROCK.value, ShotResult.MINE.value]:
                    self.my_turn = False
                    self.event_manager.check_turn_events()
                    self.network.send_data({"type": PacketType.PASS_TURN.value})
                    self.reset_turn_timer()
        else:
            if result in [ShotResult.MISS.value, ShotResult.ROCK.value, ShotResult.MINE.value]:
                self.my_turn = False
                self.event_manager.check_turn_events()
                self.network.send_data({"type": PacketType.PASS_TURN.value})
                self.reset_turn_timer()

    def handle_pass_turn(self):
        self.my_turn = True
        self.event_manager.check_turn_events()
        self.reset_turn_timer()

    def handle_incoming_chat(self, text, sticker):
        self.chat_messages.append({"sender": "Враг", "text": text, "sticker": sticker})

    def _add_system_message(self, text):
        """Вспомогательный метод для отправки системных сообщений в локальный чат"""
        self.chat_messages.append({
            "sender": "СИСТЕМА",
            "text": text,
            "sticker": None
        })

    def handle_radar_scan(self, x, y):
        results = {}
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                tx, ty = x + dx, y + dy
                if 0 <= tx < self.settings.board_size and 0 <= ty < self.settings.board_size:
                    if (tx, ty) in self.my_board.veiled_cells:
                        results[f"{tx},{ty}"] = "RADAR_EMPTY"
                        continue
                    ship = self.my_board.get_ship_at(tx, ty)
                    if ship and not ship.is_sunk and ship.name != "Submarine":
                        results[f"{tx},{ty}"] = "RADAR_FOUND"
                    else:
                        results[f"{tx},{ty}"] = "RADAR_EMPTY"
        self.network.send_data({"type": PacketType.RADAR_RESULT.value, "data": results})

    def handle_radar_result(self, data):
        for coords, status in data.items():
            tx, ty = map(int, coords.split(","))
            ui_status = "RADAR_SHIP" if status == "RADAR_FOUND" else "RADAR_EMPTY"
            self.enemy_board.shots[(tx, ty)] = ui_status
        self.ability_manager.clear_active_ability()
        self.active_strategy = None

    def handle_incoming_airstrike(self, x, y):
        targets = [(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        for tx, ty in targets:
            if 0 <= tx < self.settings.board_size and 0 <= ty < self.settings.board_size:
                res = self.my_board.register_shot(tx, ty)
                self.network.send_data({"type": PacketType.SHOT_RESULT.value, "x": tx, "y": ty, "result": res})

        self.event_manager.check_turn_events()
        self._check_game_over()

    def handle_enemy_repaired(self, x, y):
        if (x, y) in self.enemy_board.shots:
            del self.enemy_board.shots[(x, y)]

    def _check_start_game(self):
        if self.i_am_ready and self.enemy_ready:
            self.state = GameState.PLAYING.value
            self.reset_turn_timer()
            log_game.success("Игра началась!")

    def _check_game_over(self):
        if self.my_board.is_all_sunk():
            self.state = "GAME_OVER"
            self.is_winner = False
            self.chat_messages.append(
                {"sender": "СИСТЕМА", "text": "Ваш флот уничтожен! ВЫ ПРОИГРАЛИ!", "sticker": None})

    def process_placement_click(self, x, y):
        if self.state != GameState.PLACEMENT.value or self.i_am_ready: return

        ship_name = self.settings.ships_to_place[self.placement_index]
        new_ship = create_ship_by_name(ship_name)

        if self.my_board.add_ship(new_ship, x, y, self.placement_horizontal):
            self.placement_index += 1
            if self.placement_index >= len(self.settings.ships_to_place):
                self.i_am_ready = True
                self.network.send_data({"type": PacketType.READY.value})
                self._check_start_game()
                self.chat_messages.append({
                    "sender": "СИСТЕМА", "text": "Флот расставлен! Ожидаем готовности оппонента...", "sticker": None
                })

    def process_enemy_board_click(self, x, y):
        if self.state != GameState.PLAYING.value or not self.my_turn: return

        if self.active_strategy:
            is_completed = self.active_strategy.on_click(self, x, y, is_my_board=False)
            if is_completed and self.ability_manager.active_ability != AbilityType.SALVO.value:
                self.active_strategy = None
                self.ability_manager.clear_active_ability()
            return

        current_status = self.enemy_board.shots.get((x, y))

        if current_status is None or current_status in ["RADAR_SHIP", "RADAR_EMPTY"]:
            self.enemy_board.shots[(x, y)] = ShotResult.PENDING.value
            self.network.send_data({"type": PacketType.SHOT.value, "x": x, "y": y, "is_salvo": False})

    def process_shop_click(self, ability_name):
        if not self.is_ability_unlocked(ability_name): return
        if self.state != GameState.PLAYING.value or not self.my_turn: return

        alive_ships = self.my_board.get_alive_ship_names()
        if self.ability_manager.try_buy_ability(ability_name, self.economy, alive_ships):
            if ability_name == AbilityType.REPAIR.value:
                from ability_strategies import RepairStrategy
                RepairStrategy.apply(self)
                self.ability_manager.clear_active_ability()
            else:
                self.active_strategy = StrategyFactory.create_from_string(ability_name)
                if ability_name == AbilityType.VEIL.value:
                    self.reset_turn_timer()
                    self.chat_messages.append({"sender": "СИСТЕМА",
                                               "text": "ЗАВЕСА: Кликните на своем поле, чтобы задать левый верхний угол (зона 4х4).",
                                               "sticker": None})

    def send_chat_message(self, text="", sticker=None):
        if not text and not sticker: return
        self.chat_messages.append({"sender": "Вы", "text": text, "sticker": sticker})
        self.network.send_data({"type": PacketType.CHAT.value, "text": text, "sticker": sticker})
        self.chat_input_text = ""

    def process_chat_typing(self, event):
        if not self.chat_active: return
        if event.key == 13:
            self.send_chat_message(text=self.chat_input_text.strip())
        elif event.key == 8:
            self.chat_input_text = self.chat_input_text[:-1]
        else:
            if len(self.chat_input_text) < 30 and event.unicode.isprintable():
                self.chat_input_text += event.unicode

    def reset_turn_timer(self):
        self.turn_start_time = time.time()

    def get_time_left(self):
        if self.state != GameState.PLAYING.value or not self.turn_start_time: return 120
        elapsed = time.time() - self.turn_start_time
        return max(0, 120 - int(elapsed))

    def update_timer(self):
        if self.state != GameState.PLAYING.value: return
        if self.my_turn and self.get_time_left() <= 0:
            log_game.warning("Время хода истекло!")
            self.ability_manager.clear_active_ability()
            self.active_strategy = None
            self.my_turn = False
            self.event_manager.check_turn_events()
            self.network.send_data({"type": PacketType.PASS_TURN.value})
            self.reset_turn_timer()

    def is_ability_unlocked(self, ability_name):
        if self.state != GameState.PLAYING.value: return True
        alive_ships = self.my_board.get_alive_ship_names()
        return self.ability_manager.can_use_ability(ability_name, alive_ships)

    def handle_random_event(self, packet):
        event_name = packet.get("name")

        if event_name == "MINE":
            import random
            empty_cells = [(cx, cy) for cy in range(self.settings.board_size)
                           for cx in range(self.settings.board_size)
                           if self.my_board.grid[cy][cx] == 0 and (cx, cy) not in self.my_board.shots]
            if empty_cells:
                mx, my = random.choice(empty_cells)
                self.my_board.grid[my][mx] = -2
                self.chat_messages.append(
                    {"sender": "СИСТЕМА", "text": "ВНИМАНИЕ: На поле обнаружена мина!", "sticker": None})

        elif event_name == "DRIFT":
            shifts = self.my_board.apply_global_drift()
            self.chat_messages.append(
                {"sender": "СИСТЕМА", "text": "ТЕЧЕНИЕ: Малые корабли сместились!", "sticker": None})
            if shifts:
                self.network.send_data({"type": PacketType.SYNC_DRIFT.value, "shifts": shifts})

    def handle_sync_drift(self, shifts):
        """Синхронизирует смещение попаданий на вражеской доске при течении"""
        for old_x, old_y, new_x, new_y in shifts:
            if (old_x, old_y) in self.enemy_board.shots:
                status = self.enemy_board.shots.pop((old_x, old_y))
                self.enemy_board.shots[(new_x, new_y)] = status

    def process_my_board_click(self, x, y):
        """Обрабатывает клики по своему полю во время боя (через паттерн Strategy)"""
        if self.state != GameState.PLAYING.value or not self.my_turn:
            return

        if self.active_strategy:
            is_completed = self.active_strategy.on_click(self, x, y, is_my_board=True)

            if is_completed:
                self.active_strategy = None
                self.ability_manager.clear_active_ability()


    def cancel_active_ability(self):
        """Отменяет активную способность (вызывается по Esc)"""
        if self.active_strategy:
            self.active_strategy.cancel(self)
            self.active_strategy = None

        self.ability_manager.clear_active_ability()

    def update(self):
        """Вызывается каждый кадр из main.py для обновления внутренних таймеров."""
        self.update_timer()