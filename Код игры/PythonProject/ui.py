import pygame
from settings import COLOR_TEXT, COLOR_GRID, COLOR_WATER, COLOR_MISS, COLOR_HIT
from enums import ShotResult
from utils import ASSETS_DIR

TRANSLATIONS = {
    "Battleship": "Линкор", "Cruiser": "Крейсер", "Submarine": "Подлодка",
    "Destroyer": "Эсминец", "RepairShip": "Рем. судно", "Cutter": "Катер",
    "RADAR": "РАДАР", "SALVO": "ЗАЛП", "REPAIR": "РЕМОНТ",
    "VEIL": "ЗАВЕСА", "AIRSTRIKE": "АВИАУДАР"
}

class GameInterface:
    def __init__(self, screen, assets):
        pygame.font.init()
        self.screen = screen
        self.assets = assets

        self.font = pygame.font.Font(str(ASSETS_DIR / "fonts" / "pixel_font.ttf"), 16)
        self.title_font = pygame.font.Font(str(ASSETS_DIR / "fonts" / "pixel_font.ttf"), 20)

        self.cell_size = 35
        self.board_size = 12
        self.my_board_offset = (50, 130)
        self.enemy_board_offset = (500, 130)


        chat_x = 950
        chat_w = 300
        self.chat_rect = pygame.Rect(chat_x, 130, chat_w, 420)
        self.chat_input_rect = pygame.Rect(chat_x, 600, chat_w, 30)

        from utils import STICKERS_DIR
        self.chat_stickers = {}  # Маленькие для истории сообщений (30x30)
        self.menu_stickers = {}  # Крупные для меню выбора (40x40)
        self.sticker_grid_rects = {}

        chat_stickers = []
        if STICKERS_DIR.exists():
            for f in STICKERS_DIR.iterdir():
                if f.suffix.lower() == '.png':
                    chat_stickers.append(f.name)
        chat_stickers.sort(key=lambda x: int(x.split('.')[0]) if x.split('.')[0].isdigit() else 0)

        for filename in chat_stickers:
            path = STICKERS_DIR / filename
            try:
                img = pygame.image.load(str(path)).convert_alpha()
                self.chat_stickers[filename] = pygame.transform.scale(img, (30, 30))
                self.menu_stickers[filename] = pygame.transform.scale(img, (40, 40))
            except:
                pass

        # Кнопка-смайл внутри поля ввода (справа)
        btn_w, btn_h = 30, 24
        self.btn_sticker_toggle = pygame.Rect(
            self.chat_input_rect.right - btn_w - 3,
            self.chat_input_rect.y + 3,
            btn_w, btn_h
        )
        self.show_sticker_menu = False

        cols = 6
        padding = 6
        rows = max(1, (len(self.menu_stickers) - 1) // cols + 1)
        menu_height = rows * (40 + padding) + padding

        self.sticker_menu_rect = pygame.Rect(
            self.chat_rect.x,
            self.chat_input_rect.y - menu_height - 5,
            self.chat_rect.width,
            menu_height
        )

        start_x = self.sticker_menu_rect.x + padding + 12  # Чуть центрируем
        start_y = self.sticker_menu_rect.y + padding

        for idx, name in enumerate(self.menu_stickers.keys()):
            row, col = idx // cols, idx % cols
            self.sticker_grid_rects[name] = pygame.Rect(
                start_x + col * (40 + padding),
                start_y + row * (40 + padding),
                40, 40
            )


        btn_w = 205
        btn_h = 80
        shop_y = 590
        start_x = 50
        step_x = 220

        self.shop_buttons = {
            "RADAR": pygame.Rect(start_x, shop_y, btn_w, btn_h),
            "VEIL": pygame.Rect(start_x + step_x, shop_y, btn_w, btn_h),
            "SALVO": pygame.Rect(start_x + step_x * 2, shop_y, btn_w, btn_h),
            "AIRSTRIKE": pygame.Rect(start_x + step_x * 3, shop_y, btn_w, btn_h)
        }

    def update_dimensions(self, board_size, cell_size):
        """Обновляет параметры поля и пересчитывает отступы."""
        self.cell_size = cell_size
        self.board_size = board_size

        self.my_board_offset = (50, 130)
        self.enemy_board_offset = (50 + (board_size * cell_size) + 50, 130)

    def draw_board(self, board, offset, is_enemy=False):
        letters = "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯ"
        ox, oy = offset

        # Отрисовка координат
        for i in range(board.size):
            let_char = letters[i] if i < len(letters) else f"A{i}"
            let_surf = self.font.render(let_char, False, COLOR_TEXT)
            self.screen.blit(let_surf, (ox + i * self.cell_size + (self.cell_size // 3), oy - 22))
            num_surf = self.font.render(str(i + 1), False, COLOR_TEXT)
            self.screen.blit(num_surf, (ox - 25, oy + i * self.cell_size + (self.cell_size // 4)))

        for y in range(board.size):
            for x in range(board.size):
                rect = pygame.Rect(ox + x * self.cell_size, oy + y * self.cell_size, self.cell_size, self.cell_size)

                water = self.assets.get("water")
                if water:
                    self.screen.blit(water, rect.topleft)
                else:
                    pygame.draw.rect(self.screen, COLOR_WATER, rect)

                if not is_enemy:
                    if board.grid[y][x] == -1:
                        rock = self.assets.get("rock")
                        self.screen.blit(rock, rect.topleft) if rock else pygame.draw.rect(self.screen, (60, 40, 20), rect)
                    elif board.grid[y][x] == -2:
                        mine = self.assets.get("mine")
                        self.screen.blit(mine, rect.topleft) if mine else pygame.draw.rect(self.screen, (200, 180, 0), rect)

                if (x, y) in board.veiled_cells:
                    veil = self.assets.get("veil")
                    if veil:
                        self.screen.blit(veil, rect.topleft)
                    else:
                        veil_surface = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                        veil_surface.fill((150, 150, 150, 128))
                        self.screen.blit(veil_surface, rect.topleft)

                pygame.draw.rect(self.screen, (10, 15, 20), rect, 1)

        if not is_enemy:
            for ship in board.ships:
                orientation = "h" if ship.is_horizontal else "v"
                sprite_name = f"{ship.name.lower()}_{orientation}"
                full_sprite = self.assets.get(sprite_name)

                if ship.coordinates:
                    head_x, head_y = ship.coordinates[0]
                    px = ox + head_x * self.cell_size
                    py = oy + head_y * self.cell_size

                    if full_sprite:
                        self.screen.blit(full_sprite, (px, py))
                    else:
                        for cx, cy in ship.coordinates:
                            rect = pygame.Rect(ox + cx * self.cell_size, oy + cy * self.cell_size, self.cell_size, self.cell_size)
                            pygame.draw.rect(self.screen, (100, 100, 100), rect)

        for y in range(board.size):
            for x in range(board.size):
                if (x, y) in board.shots:
                    rect = pygame.Rect(ox + x * self.cell_size, oy + y * self.cell_size, self.cell_size, self.cell_size)
                    status = board.shots[(x, y)]

                    if status == "RADAR_SHIP":
                        radar_surf = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                        radar_surf.fill((50, 255, 50, 100))
                        self.screen.blit(radar_surf, rect.topleft)
                        pygame.draw.rect(self.screen, (50, 255, 50), rect, 2)
                    elif status == "RADAR_EMPTY":
                        radar_surf = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                        radar_surf.fill((50, 150, 255, 80))
                        self.screen.blit(radar_surf, rect.topleft)
                        pygame.draw.rect(self.screen, (50, 150, 255), rect, 1)
                    elif status == ShotResult.PENDING.value:
                        pending_surf = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                        pending_surf.fill((255, 255, 255, 80))
                        self.screen.blit(pending_surf, rect.topleft)
                        pygame.draw.line(self.screen, (255, 255, 255), rect.topleft, rect.bottomright, 2)
                        pygame.draw.line(self.screen, (255, 255, 255), rect.topright, rect.bottomleft, 2)
                    else:
                        if is_enemy and status in ["HIT", "ARMOR_HIT", "SUNK"]:
                            pygame.draw.rect(self.screen, (90, 100, 110), rect)
                            pygame.draw.rect(self.screen, (50, 60, 70), rect, 2)

                        overlay_name = "miss" if status == "MISS" else "hit"
                        if status == "ARMOR_HIT": overlay_name = "hit"
                        if status == "MINE": overlay_name = "hit"
                        if status == "SUNK": overlay_name = "hit"

                        overlay = self.assets.get(overlay_name)
                        if overlay:
                            self.screen.blit(overlay, rect.topleft)
                        else:
                            color = COLOR_MISS if status == "MISS" else COLOR_HIT
                            pygame.draw.rect(self.screen, color, rect)

    def render(self, controller):
        self.screen.fill((20, 20, 25))

        if controller.state == "LOBBY":
            status_text = "ОЖИДАНИЕ ВТОРОГО ИГРОКА..." if controller.is_server else "СИНХРОНИЗАЦИЯ ЛОББИ..."
        elif controller.state == "PLACEMENT":
            ship_name = controller.settings.ships_to_place[controller.placement_index] if not controller.i_am_ready else ""
            status_text = "ОЖИДАНИЕ ВРАГА..." if controller.i_am_ready else f"РАССТАНОВКА: {TRANSLATIONS.get(ship_name, ship_name)}"
        elif controller.state == "GAME_OVER":
            status_text = "ПОБЕДА!" if getattr(controller, 'is_winner', False) else "ВЫ ПРОИГРАЛИ!"
        else:
            if controller.active_strategy:
                status_text = controller.active_strategy.get_cursor_hint()
            else:
                ab = controller.ability_manager.active_ability
                status_text = f"АКТИВНО: {ab}. Выберите цель!" if ab else ("ВАШ ХОД" if controller.my_turn else "ХОД ПРОТИВНИКА")

        self.screen.blit(self.title_font.render(status_text, False, (50, 200, 120) if "ХОД" in status_text else COLOR_TEXT), (50, 20))
        self.screen.blit(self.title_font.render(f"Баланс: {controller.economy.money}$", False, (230, 190, 40)), (950, 20))

        if controller.state == "PLAYING":
            t = controller.get_time_left()
            self.screen.blit(self.title_font.render(f"{t // 60:02d}:{t % 60:02d}", False, (255, 50, 50) if t < 15 else (255, 255, 255)), (440, 20))

        if controller.state != "LOBBY":
            self.draw_board(controller.my_board, self.my_board_offset, is_enemy=False)

            my_avatar = controller.my_profile.get("avatar", "1.png")
            if my_avatar in self.chat_stickers:
                self.screen.blit(self.chat_stickers[my_avatar], (self.my_board_offset[0], 65))
            self.screen.blit(self.title_font.render(f"{controller.my_profile['nickname']}", False, (150, 200, 255)),
                             (self.my_board_offset[0] + 40, 70))

            if controller.state not in ["PLACEMENT"]:
                self.draw_board(controller.enemy_board, self.enemy_board_offset, is_enemy=True)

                en_avatar = controller.enemy_profile.get("avatar", "1.png")
                if en_avatar in self.chat_stickers:
                    self.screen.blit(self.chat_stickers[en_avatar], (self.enemy_board_offset[0], 65))
                self.screen.blit(self.title_font.render(f"{controller.enemy_profile['nickname']}", False, (255, 150, 150)),
                                 (self.enemy_board_offset[0] + 40, 70))

        if controller.state == "PLACEMENT" and not controller.i_am_ready:
            mx, my = pygame.mouse.get_pos()
            hover_cell = self.get_cell_from_click((mx, my), *self.my_board_offset, self.board_size)

            if hover_cell:
                hx, hy = hover_cell
                ship_name = controller.settings.ships_to_place[controller.placement_index]
                from entities.ship import create_ship_by_name
                length = create_ship_by_name(ship_name).size
                is_horiz = controller.placement_horizontal

                if is_horiz:
                    draw_length = min(length, self.board_size - hx)
                    surf_size = (self.cell_size * draw_length, self.cell_size)
                else:
                    draw_length = min(length, self.board_size - hy)
                    surf_size = (self.cell_size, self.cell_size * draw_length)

                preview_surf = pygame.Surface(surf_size, pygame.SRCALPHA)
                if draw_length == length:
                    preview_surf.fill((100, 255, 100, 120))
                else:
                    preview_surf.fill((255, 100, 100, 120))

                px = self.my_board_offset[0] + hx * self.cell_size
                py = self.my_board_offset[1] + hy * self.cell_size
                self.screen.blit(preview_surf, (px, py))
                pygame.draw.rect(self.screen, (255, 255, 255), (px, py, surf_size[0], surf_size[1]), 2)

        if controller.state not in ["LOBBY", "PLACEMENT"]:
            self.draw_unified_chat(controller)
            for name, rect in self.shop_buttons.items():
                cost = controller.ability_manager.get_price(name)
                is_unlocked = controller.is_ability_unlocked(name)

                bg_color = (70, 100, 130) if (is_unlocked and controller.economy.money >= cost) else (40, 40, 40)
                pygame.draw.rect(self.screen, bg_color, rect, border_radius=8)
                pygame.draw.rect(self.screen, COLOR_GRID, rect, 2, border_radius=8)

                icon_img = self.assets.get(f"icon_{name.lower()}")
                if icon_img:
                    scaled_icon = pygame.transform.scale(icon_img, (50, 50))
                    if not is_unlocked: scaled_icon.set_alpha(100)
                    self.screen.blit(scaled_icon, (rect.x + 15, rect.centery - 25))

                name_color = (255, 255, 255) if is_unlocked else (150, 150, 150)
                cost_color = (230, 190, 40) if is_unlocked else (100, 100, 100)

                name_surf = self.font.render(TRANSLATIONS.get(name, name), False, name_color)
                cost_surf = self.font.render(f"{cost}$" if is_unlocked else "БЛОК", False, cost_color)

                self.screen.blit(name_surf, (rect.x + 65, rect.y + 20))
                self.screen.blit(cost_surf, (rect.x + 75, rect.y + 40))

        pygame.display.flip()

    def draw_unified_chat(self, controller):
        pygame.draw.rect(self.screen, (25, 25, 30), self.chat_rect, border_radius=4)
        pygame.draw.rect(self.screen, COLOR_GRID, self.chat_rect, 1, border_radius=4)

        # Отрисовка истории сообщений
        y_pos = self.chat_rect.bottom - 10
        for msg in reversed(controller.chat_messages[-20:]):
            if y_pos < self.chat_rect.top + 20: break

            is_sys = (msg['sender'] == "СИСТЕМА")
            is_me = (msg['sender'] == "Вы")
            color = (255, 210, 80) if is_sys else ((100, 200, 100) if is_me else (200, 100, 100))

            if msg.get("sticker") and msg["sticker"] in self.chat_stickers:
                y_pos -= 35
                self.screen.blit(self.chat_stickers[msg["sticker"]], (self.chat_rect.x + 15, y_pos))

                y_pos -= 20
                enemy_name = str(controller.enemy_profile.get('nickname', 'Враг')).strip()
                name_str = "Вы:" if is_me else f"{enemy_name}:"
                name_surf = self.font.render(name_str, False, (150, 150, 150))
                self.screen.blit(name_surf, (self.chat_rect.x + 10, y_pos))

                y_pos -= 10

            else:
                prefix = "" if is_sys else ("Вы: " if is_me else f"{controller.enemy_profile['nickname']}: ")
                full_text = prefix + msg['text']

                words = full_text.split(' ')
                lines = []
                current_line = ""
                for word in words:
                    test_line = current_line + word + " "
                    if self.font.size(test_line)[0] < self.chat_rect.width - 20:
                        current_line = test_line
                    else:
                        lines.append(current_line)
                        current_line = word + " "
                if current_line: lines.append(current_line)

                for line in reversed(lines):
                    if y_pos < self.chat_rect.top + 20: break
                    y_pos -= 18
                    self.screen.blit(self.font.render(line, False, color), (self.chat_rect.x + 10, y_pos))

                y_pos -= 8 # Доп отступ

        input_bg = (40, 40, 50) if controller.chat_active else (20, 20, 25)
        pygame.draw.rect(self.screen, input_bg, self.chat_input_rect, border_radius=4)
        pygame.draw.rect(self.screen, COLOR_GRID, self.chat_input_rect, 1, border_radius=4)

        display_text = controller.chat_input_text + (
            "|" if controller.chat_active and pygame.time.get_ticks() % 1000 < 500 else "")
        if not display_text and not controller.chat_active: display_text = "Сообщение..."

        text_surf = self.font.render(display_text, False, COLOR_TEXT)
        visible_rect = pygame.Rect(0, 0, self.chat_input_rect.width - 45, text_surf.get_height())
        if text_surf.get_width() > visible_rect.width:
            visible_rect.x = text_surf.get_width() - visible_rect.width

        self.screen.blit(text_surf, (self.chat_input_rect.x + 5, self.chat_input_rect.y + 7), visible_rect)

        pygame.draw.rect(self.screen, (50, 60, 75) if self.show_sticker_menu else (30, 40, 50),
                         self.btn_sticker_toggle, border_radius=4)

        arrow = "↑" if self.show_sticker_menu else "↓"
        arrow_surf = self.font.render(arrow, True, (255, 200, 50))
        self.screen.blit(arrow_surf, (
            self.btn_sticker_toggle.centerx - arrow_surf.get_width() // 2,
            self.btn_sticker_toggle.centery - arrow_surf.get_height() // 2
        ))

        if self.show_sticker_menu:
            pygame.draw.rect(self.screen, (25, 30, 40), self.sticker_menu_rect, border_radius=8)
            pygame.draw.rect(self.screen, (0, 255, 255), self.sticker_menu_rect, 2, border_radius=8)

            mouse_pos = pygame.mouse.get_pos()
            for name, rect in self.sticker_grid_rects.items():
                if rect.collidepoint(mouse_pos):
                    pygame.draw.rect(self.screen, (50, 70, 90), rect.inflate(4, 4), border_radius=4)
                self.screen.blit(self.menu_stickers[name], rect.topleft)

    def handle_chat_click(self, mouse_pos):
        """
        Обрабатывает клики по кнопке смайла и меню стикеров.
        Возвращает имя стикера, если он был выбран, иначе None.
        """
        if self.btn_sticker_toggle.collidepoint(mouse_pos):
            self.show_sticker_menu = not self.show_sticker_menu
            return None

        if self.show_sticker_menu:
            if self.sticker_menu_rect.collidepoint(mouse_pos):
                for name, rect in self.sticker_grid_rects.items():
                    if rect.collidepoint(mouse_pos):
                        self.show_sticker_menu = False
                        return name
                return None
            else:
                self.show_sticker_menu = False

        return None

    def get_cell_from_click(self, mouse_pos, ox, oy, board_size):
        mx, my = mouse_pos
        pixel_size = board_size * self.cell_size
        if ox <= mx < ox + pixel_size and oy <= my < oy + pixel_size:
            return (mx - ox) // self.cell_size, (my - oy) // self.cell_size
        return None

    def get_ability_click(self, mouse_pos):
        for name, rect in self.shop_buttons.items():
            if rect.collidepoint(mouse_pos):
                return name
        return None
