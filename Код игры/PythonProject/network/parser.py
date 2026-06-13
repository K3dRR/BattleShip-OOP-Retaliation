from enums import PacketType
from utils import log_parser, is_valid_coordinates


class NetworkParser:
    def __init__(self, controller):
        self.controller = controller

    def parse_packet(self, packet):
        p_type = packet.get("type")

        if p_type in (PacketType.SHOT.value, PacketType.RADAR_SCAN.value, PacketType.AIRSTRIKE.value):
            x, y = packet.get("x"), packet.get("y")
            bs = self.controller.settings.board_size

            if not is_valid_coordinates(x, y, bs):
                log_parser.warning(f"Отклонён пакет с неверными координатами: {packet}")
                return

            if p_type == PacketType.SHOT.value and self.controller.my_turn:
                log_parser.warning("Противник пытается стрелять, когда сейчас наш ход!")
                return


        if p_type == PacketType.CONNECT_SYNC.value and self.controller.is_server:
            self.controller.send_lobby_rules()

        elif p_type == PacketType.LOBBY_RULES.value and not self.controller.is_server:
            self.controller.apply_lobby_rules(packet.get("data"))

        elif p_type == PacketType.PROFILE_SYNC.value:
            self.controller.handle_profile_sync(packet.get("profile"))

        elif p_type == PacketType.READY.value:
            self.controller.handle_enemy_ready()

        elif p_type == PacketType.SHOT.value:
            self.controller.handle_incoming_shot(
                packet["x"], packet["y"], packet.get("is_salvo", False)
            )

        elif p_type == PacketType.SHOT_RESULT.value:
            self.controller.handle_shot_result(
                packet["x"], packet["y"], packet["result"]
            )

        elif p_type == PacketType.PASS_TURN.value:
            self.controller.handle_pass_turn()

        elif p_type == PacketType.CHAT.value:
            self.controller.handle_incoming_chat(
                packet.get("text", ""), packet.get("sticker")
            )

        elif p_type == PacketType.RADAR_SCAN.value:
            self.controller.handle_radar_scan(packet["x"], packet["y"])

        elif p_type == PacketType.RADAR_RESULT.value:
            self.controller.handle_radar_result(packet["data"])

        elif p_type == PacketType.AIRSTRIKE.value:
            self.controller.handle_incoming_airstrike(packet["x"], packet["y"])

        elif p_type == PacketType.ENEMY_REPAIRED.value:
            self.controller.handle_enemy_repaired(packet["x"], packet["y"])

        elif p_type == PacketType.ENEMY_VEILED.value:
            self.controller.enemy_board.apply_veil_zone(packet["x"], packet["y"])

        elif p_type == PacketType.GAME_OVER.value:
            self.controller.state = "GAME_OVER"

        elif p_type == PacketType.RANDOM_EVENT.value:
            self.controller.handle_random_event(packet)

        elif p_type == PacketType.SYNC_DRIFT.value:
            self.controller.handle_sync_drift(packet["shifts"])