import pygame
import socket
import sys
import os
from systems.profile_manager import ProfileManager
from settings import COLOR_TEXT, WINDOW_WIDTH as MENU_WIDTH, WINDOW_HEIGHT as MENU_HEIGHT
from ui_elements import InputField
from utils import ASSETS_DIR


def get_local_ip():
    """Получает локальный IP-адрес компьютера для отображения в меню хоста."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip


class MainMenu:
    def __init__(self, screen, music_manager, asset_manager=None):
        self.screen = screen
        self.music_manager = music_manager
        self.assets = asset_manager
        self.profile_mgr = ProfileManager()

        self.font = pygame.font.Font(str(ASSETS_DIR / "fonts" / "pixel_font.ttf"), 20)
        self.small_font = pygame.font.Font(str(ASSETS_DIR / "fonts" / "pixel_font.ttf"), 16)
        self.title_font = pygame.font.Font(str(ASSETS_DIR / "fonts" / "pixel_font.ttf"), 40)

        self.btn_prev = pygame.Rect(0, 0, 40, 40)
        self.btn_play = pygame.Rect(0, 0, 40, 40)
        self.btn_next = pygame.Rect(0, 0, 40, 40)
        self.is_music_paused = False

        self.local_ip = get_local_ip()
        self.state = "MAIN"


        btn_w = 340
        btn_h = 55
        center_x = MENU_WIDTH // 2 - btn_w // 2

        self.btn_host = pygame.Rect(center_x, 180, btn_w, btn_h)
        self.btn_join = pygame.Rect(center_x, 260, btn_w, btn_h)
        self.btn_profile = pygame.Rect(center_x, 340, btn_w, btn_h)
        self.btn_rules = pygame.Rect(center_x, 420, btn_w, btn_h)
        self.btn_exit = pygame.Rect(center_x, 505, btn_w, btn_h)


        self.btn_connect = pygame.Rect(center_x, 420, btn_w, btn_h)
        self.btn_back = pygame.Rect(center_x, 500, btn_w, btn_h)
        self.btn_rules_back = pygame.Rect(center_x, 570, btn_w, btn_h)


        self.selected_size = 12
        self.btn_size_8 = pygame.Rect(MENU_WIDTH // 2 - 210, 280, 120, 50)
        self.btn_size_12 = pygame.Rect(MENU_WIDTH // 2 - 60, 280, 120, 50)
        self.btn_size_16 = pygame.Rect(MENU_WIDTH // 2 + 90, 280, 120, 50)
        self.btn_start_server = pygame.Rect(center_x, 420, btn_w, btn_h)


        self.player_name = self.profile_mgr.data["nickname"]
        self.name_input = InputField(MENU_WIDTH // 2 - 150, 180, 300, 50, self.font, "Введите имя")
        self.btn_profile_save = pygame.Rect(center_x, 620, btn_w, btn_h)


        self.avatars = {}
        self.avatar_buttons = {}

        from utils import STICKERS_DIR
        sticker_files = []
        if STICKERS_DIR.exists():
            for f in STICKERS_DIR.iterdir():
                if f.suffix.lower() == '.png':
                    sticker_files.append(f.name)

        sticker_files.sort(key=lambda x: int(x.split('.')[0]) if x.split('.')[0].isdigit() else 0)

        if not sticker_files:
            sticker_files = ["1.png", "2.png", "3.png"]

        cols = min(8, len(sticker_files))
        spacing_x, spacing_y = 75, 75
        grid_width = cols * spacing_x
        start_x = MENU_WIDTH // 2 - grid_width // 2 + 10
        start_y = 290

        for i, filename in enumerate(sticker_files):
            path = STICKERS_DIR / filename
            row, col = i // cols, i % cols

            rect = pygame.Rect(start_x + (col * spacing_x), start_y + (row * spacing_y), 60, 60)
            self.avatar_buttons[filename] = rect

            if path.exists():
                try:
                    img = pygame.transform.scale(pygame.image.load(str(path)).convert_alpha(), (60, 60))
                    self.avatars[filename] = img
                except:
                    pass

            if filename not in self.avatars:
                fallback = pygame.Surface((60, 60))
                fallback.fill((60, 70, 90))
                num_surf = self.small_font.render(filename.split('.')[0], True, (255, 255, 255))
                fallback.blit(num_surf, (30 - num_surf.get_width() // 2, 30 - num_surf.get_height() // 2))
                self.avatars[filename] = fallback


        self.rules_text = [
            "=== ПРАВИЛА ИГРЫ ===",
            "",
            "1. РАССТАНОВКА: Корабли не касаются (Правило 3х3).",
            "   ЛКМ - ставить, 'R' - поворот.",
            "",
            "2. БОЙ (120 сек/ход): Попадание = доп. ход.",
            "   Линкор имеет 1 ед. брони (игнорит 1-й урон).",
            "",
            "3. МАГАЗИН (Требует живого корабля):",
            "   - РАДАР (300$): Скан 3х3. (Нужна Подлодка)",
            "   - ЗАВЕСА (400$): Дым 4х4. Сдвиг. (Эсминец)",
            "   - ЗАЛП (500$): 3 выстрела. (Линкор)",
            "   - РЕМОНТ (600$): Чинит 1 палубу. (Всегда)",
            "   - АВИАУДАР (800$): Урон крестом. (Крейсер)",
            "",
            "4. СОБЫТИЯ (Каждый нечетный ход, шанс ~20%):",
            "   - ТЕЧЕНИЕ: Сдвигает малые корабли.",
            "   - МИНА: Тайная ловушка, взрыв 3х3."
        ]

    def draw_button(self, rect, text, is_selected=False):
        """Отрисовка кнопки с неоновым свечением при наведении."""
        mouse_pos = pygame.mouse.get_pos()
        is_hovered = rect.collidepoint(mouse_pos)

        if is_hovered or is_selected:
            bg_color = (20, 60, 80, 230)
            border_color = (0, 255, 255)
            text_color = (255, 255, 255)
        else:
            bg_color = (15, 25, 35, 210)
            border_color = (60, 80, 110)
            text_color = (180, 200, 220)

        btn_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        btn_surf.fill(bg_color)
        self.screen.blit(btn_surf, rect.topleft)
        pygame.draw.rect(self.screen, border_color, rect, 2, border_radius=5)

        text_surf = self.font.render(text, False, text_color)
        text_rect = text_surf.get_rect(center=rect.center)
        self.screen.blit(text_surf, text_rect)

    def draw_background(self):
        """Отрисовывает фон с параллаксом и статичный терминал."""
        if self.assets:
            bg_sprite = self.assets.get("menu_bg")

            mouse_x, mouse_y = pygame.mouse.get_pos()
            offset_x = mouse_x - (MENU_WIDTH // 2)
            offset_y = mouse_y - (MENU_HEIGHT // 2)

            bg_x = -30 + (offset_x * -0.03)
            bg_y = -20 + (offset_y * -0.03)

            self.screen.blit(bg_sprite, (bg_x, bg_y))

            panel_width = 920
            panel_height = 640
            panel_y = 50
            panel_x = MENU_WIDTH // 2 - panel_width // 2

            term_sprite = self.assets.get("menu_terminal", fallback_size=(panel_width, panel_height))
            term_sprite = pygame.transform.scale(term_sprite, (panel_width, panel_height))
            self.screen.blit(term_sprite, (panel_x, panel_y))


            if self.state != "MAIN":
                dim_surf = pygame.Surface((panel_width - 40, panel_height - 40), pygame.SRCALPHA)
                dim_surf.fill((15, 20, 25, 220))
                self.screen.blit(dim_surf, (panel_x + 20, panel_y + 20))
        else:
            self.screen.fill((12, 16, 24))

    def run(self):
        """Главный цикл меню. Возвращает кортеж (is_server, ip_address, settings)."""
        clock = pygame.time.Clock()
        if self.music_manager:
            self.music_manager.switch_state("MENU")

        while True:
            self.draw_background()

            if self.state == "MAIN":
                self.draw_button(self.btn_host, "Создать Лобби")
                self.draw_button(self.btn_join, "Подключиться")
                self.draw_button(self.btn_profile, "Профиль")
                self.draw_button(self.btn_rules, "Правила Игры")
                self.draw_button(self.btn_exit, "Выход")


            elif self.state == "PROFILE":
                title_surf = self.title_font.render("ПРОФИЛЬ ИГРОКА", True, (100, 200, 255))
                self.screen.blit(title_surf, (MENU_WIDTH // 2 - title_surf.get_width() // 2, 70))

                hint_name = self.font.render("Ваш позывной:", True, COLOR_TEXT)
                self.screen.blit(hint_name, (MENU_WIDTH // 2 - hint_name.get_width() // 2, 140))
                self.name_input.draw(self.screen)

                hint_avatar = self.font.render("Выберите аватар:", True, COLOR_TEXT)
                self.screen.blit(hint_avatar, (MENU_WIDTH // 2 - hint_avatar.get_width() // 2, 250))

                current_avatar = self.profile_mgr.data["avatar"]
                for name, rect in self.avatar_buttons.items():
                    if name in self.avatars:
                        bg_rect = rect.inflate(10, 10)
                        pygame.draw.rect(self.screen, (20, 30, 40), bg_rect, border_radius=8)
                        self.screen.blit(self.avatars[name], rect.topleft)

                        if name == current_avatar:
                            pygame.draw.rect(self.screen, (0, 255, 255), bg_rect, 3, border_radius=8)
                        elif bg_rect.collidepoint(pygame.mouse.get_pos()):
                            pygame.draw.rect(self.screen, (255, 255, 255), bg_rect, 1, border_radius=8)

                prof = self.profile_mgr.data
                stats_text = f"Сыграно матчей: {prof['matches_played']}   |   Побед: {prof['wins']}"
                stats_surf = self.font.render(stats_text, True, (150, 220, 150))
                self.screen.blit(stats_surf, (MENU_WIDTH // 2 - stats_surf.get_width() // 2, 560))

                self.draw_button(self.btn_profile_save, "Сохранить и выйти")

            elif self.state == "HOST_SETTINGS":
                title_surf = self.title_font.render("НАСТРОЙКИ ЛОББИ", True, (220, 200, 100))
                self.screen.blit(title_surf, (MENU_WIDTH // 2 - title_surf.get_width() // 2, 110))

                ip_surf = self.small_font.render(f"Ваш локальный IP: {self.local_ip}", True, (150, 180, 220))
                self.screen.blit(ip_surf, (MENU_WIDTH // 2 - ip_surf.get_width() // 2, 170))

                hint_surf = self.font.render("Выберите размер карты:", True, COLOR_TEXT)
                self.screen.blit(hint_surf, (MENU_WIDTH // 2 - hint_surf.get_width() // 2, 220))

                self.draw_button(self.btn_size_8, "8x8", is_selected=(self.selected_size == 8))
                self.draw_button(self.btn_size_12, "12x12", is_selected=(self.selected_size == 12))
                self.draw_button(self.btn_size_16, "16x16", is_selected=(self.selected_size == 16))

                ships_count = 5 if self.selected_size == 8 else (10 if self.selected_size == 12 else 15)
                info_surf = self.font.render(f"Размер флота: {ships_count} кораблей", True, (150, 200, 255))
                self.screen.blit(info_surf, (MENU_WIDTH // 2 - info_surf.get_width() // 2, 350))

                self.draw_button(self.btn_start_server, "Запустить сервер")
                self.draw_button(self.btn_back, "Назад")


            elif self.state == "JOIN":
                title_surf = self.title_font.render("ПОДКЛЮЧЕНИЕ", True, (100, 220, 100))
                self.screen.blit(title_surf, (MENU_WIDTH // 2 - title_surf.get_width() // 2, 110))

                hint_surf = self.font.render("Введите IP-адрес хоста:", True, COLOR_TEXT)
                self.screen.blit(hint_surf, (MENU_WIDTH // 2 - hint_surf.get_width() // 2, 220))

                input_rect = pygame.Rect(MENU_WIDTH // 2 - 170, 280, 340, 45)
                pygame.draw.rect(self.screen, (20, 20, 20, 200), input_rect)
                pygame.draw.rect(self.screen, COLOR_TEXT, input_rect, 2)

                ip_text = self.font.render(self.input_ip + ("|" if pygame.time.get_ticks() % 1000 < 500 else ""), True,
                                           (200, 200, 100))
                self.screen.blit(ip_text, (input_rect.x + 10, input_rect.y + 10))

                self.draw_button(self.btn_connect, "Старт!")
                self.draw_button(self.btn_back, "Назад")

            elif self.state == "RULES":
                y_offset = 100
                for line in self.rules_text:
                    text_surf = self.small_font.render(line, False, (160, 220, 200))
                    self.screen.blit(text_surf, (MENU_WIDTH // 2 - 370, y_offset))
                    y_offset += 26

                self.draw_button(self.btn_rules_back, "Понятно")

            sw = self.screen.get_width()
            self.btn_prev.topleft = (sw - 160, 20)
            self.btn_play.topleft = (sw - 110, 20)
            self.btn_next.topleft = (sw - 60, 20)

            mouse_pos = pygame.mouse.get_pos()
            for btn in (self.btn_prev, self.btn_play, self.btn_next):
                color = (50, 70, 90) if btn.collidepoint(mouse_pos) else (30, 40, 50)
                pygame.draw.rect(self.screen, color, btn, border_radius=8)
                pygame.draw.rect(self.screen, (0, 255, 255), btn, 1, border_radius=8)


            pygame.draw.polygon(self.screen, (200, 200, 200), [(self.btn_prev.x + 26, self.btn_prev.y + 12),
                                                               (self.btn_prev.x + 26, self.btn_prev.y + 28),
                                                               (self.btn_prev.x + 14, self.btn_prev.y + 20)])
            pygame.draw.line(self.screen, (200, 200, 200), (self.btn_prev.x + 12, self.btn_prev.y + 12),
                             (self.btn_prev.x + 12, self.btn_prev.y + 28), 2)


            if self.is_music_paused:
                pygame.draw.polygon(self.screen, (50, 255, 50), [(self.btn_play.x + 15, self.btn_play.y + 12),
                                                                 (self.btn_play.x + 15, self.btn_play.y + 28),
                                                                 (self.btn_play.x + 29, self.btn_play.y + 20)])
            else:
                pygame.draw.rect(self.screen, (255, 200, 50), (self.btn_play.x + 13, self.btn_play.y + 12, 5, 16))
                pygame.draw.rect(self.screen, (255, 200, 50), (self.btn_play.x + 22, self.btn_play.y + 12, 5, 16))


            pygame.draw.polygon(self.screen, (200, 200, 200), [(self.btn_next.x + 14, self.btn_next.y + 12),
                                                               (self.btn_next.x + 14, self.btn_next.y + 28),
                                                               (self.btn_next.x + 26, self.btn_next.y + 20)])
            pygame.draw.line(self.screen, (200, 200, 200), (self.btn_next.x + 28, self.btn_next.y + 12),
                             (self.btn_next.x + 28, self.btn_next.y + 28), 2)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if self.music_manager:
                    self.music_manager.process_event(event)

                if self.state == "PROFILE":
                    if self.name_input.handle_event(event):
                        self.profile_mgr.data["nickname"] = self.name_input.text
                        self.profile_mgr.save()

                if event.type == pygame.KEYDOWN and self.state == "JOIN":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "MAIN"
                    elif event.key == pygame.K_BACKSPACE:
                        self.input_ip = self.input_ip[:-1]
                    elif event.key == pygame.K_RETURN and self.input_ip:
                        return False, self.input_ip, None
                    elif event.unicode.isprintable() and len(self.input_ip) < 15:
                        if event.unicode in "0123456789.":
                            self.input_ip += event.unicode

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mouse_pos = pygame.mouse.get_pos()

                    if self.btn_play.collidepoint(mouse_pos):
                        self.is_music_paused = not self.is_music_paused
                        if self.is_music_paused:
                            pygame.mixer.music.pause()
                        else:
                            pygame.mixer.music.unpause()
                        continue

                    elif self.btn_next.collidepoint(mouse_pos):
                        if hasattr(self.music_manager, 'next_track'):
                            self.music_manager.next_track()
                        else:
                            print("Включить следующий трек")
                        continue

                    elif self.btn_prev.collidepoint(mouse_pos):
                        if hasattr(self.music_manager, 'prev_track'):
                            self.music_manager.prev_track()
                        else:
                            print("Включить предыдущий трек")
                        continue

                    if self.state == "MAIN":
                        if self.btn_host.collidepoint(mouse_pos):
                            self.state = "HOST_SETTINGS"
                        elif self.btn_join.collidepoint(mouse_pos):
                            self.state = "JOIN"
                            self.input_ip = ""
                        elif self.btn_profile.collidepoint(mouse_pos):
                            self.state = "PROFILE"
                            self.name_input.text = self.profile_mgr.data["nickname"]
                        elif self.btn_rules.collidepoint(mouse_pos):
                            self.state = "RULES"
                        elif self.btn_exit.collidepoint(mouse_pos):
                            pygame.quit()
                            sys.exit()

                    elif self.state == "PROFILE":
                        for name, rect in self.avatar_buttons.items():
                            if rect.collidepoint(mouse_pos):
                                self.profile_mgr.data["avatar"] = name
                                self.profile_mgr.save()
                                break

                        if self.btn_profile_save.collidepoint(mouse_pos):
                            self.profile_mgr.data["nickname"] = self.name_input.text
                            self.profile_mgr.save()
                            self.state = "MAIN"

                    elif self.state == "HOST_SETTINGS":
                        if self.btn_size_8.collidepoint(mouse_pos):
                            self.selected_size = 8
                        elif self.btn_size_12.collidepoint(mouse_pos):
                            self.selected_size = 12
                        elif self.btn_size_16.collidepoint(mouse_pos):
                            self.selected_size = 16
                        elif self.btn_start_server.collidepoint(mouse_pos):
                            return True, self.local_ip, {"board_size": self.selected_size}
                        elif self.btn_back.collidepoint(mouse_pos):
                            self.state = "MAIN"

                    elif self.state == "JOIN":
                        if self.btn_connect.collidepoint(mouse_pos) and self.input_ip:
                            from utils import is_valid_ipv4
                            if is_valid_ipv4(self.input_ip):
                                return False, self.input_ip, None
                            else:
                                print("[MENU] Некорректный IP-адрес")
                        elif self.btn_back.collidepoint(mouse_pos):
                            self.state = "MAIN"

                    elif self.state == "RULES":
                        if self.btn_rules_back.collidepoint(mouse_pos):
                            self.state = "MAIN"

            clock.tick(60)