"""
asset_manager.py - Менеджер графических ресурсов

Загружает и нарезает атлас текстур (spritesheet) на отдельные узлы визуализации.
Использует абсолютные пути через utils.py для корректной работы из любой директории.

Ключевые улучшения:
- Абсолютные пути (BASE_DIR)
- Очистка кэша при ресайзе (предотвращает утечку памяти)
- Корректная работа с PNG (convert_alpha без set_colorkey)
- Защищённая загрузка (fallback на заглушки при ошибке)
"""

import pygame
import os
from utils import ASSETS_DIR, log_assets


class AssetManager:
    def __init__(self, cell_size):
        self.cell_size = cell_size
        self.images = {}

        self.atlas_path = ASSETS_DIR / "spritesheet.png"
        self.sheet = None

        if self.atlas_path.exists():
            try:
                self.sheet = pygame.image.load(str(self.atlas_path)).convert_alpha()
                log_assets.success(f"Атлас текстур загружен: {self.atlas_path}")
            except pygame.error as e:
                log_assets.error(f"Ошибка загрузки атласа: {e}")
        else:
            log_assets.warning(f"Атлас не найден: {self.atlas_path}. Будут использованы заглушки.")

    def clear_cache(self):
        """
        Очищает кэш загруженных текстур.
        Вызывается перед повторной загрузкой (например, при ресайзе ячейки),
        чтобы предотвратить утечку памяти от старых спрайтов.
        """
        self.images.clear()
        log_assets.info("Кэш текстур очищен.")

    def load_core_assets(self):
        self.clear_cache()

        if not self.sheet:
            log_assets.warning("Атлас не загружен, используются заглушки.")
            return

        img_w, img_h = self.sheet.get_size()


        cell_px = img_w // 8

        icon_row = (img_h // cell_px) - 1

        grid_data = {
            # === ВОДА И ЭФФЕКТЫ ===
            "water": (3, 0, 1, 1),
            "miss": (4, 0, 1, 1),
            "rock": (5, 0, 1, 1),
            "veil": (6, 0, 1, 1),
            "hit": (7, 0, 1, 1),
            "mine": (6, 1, 1, 1),
            "armor_hit": (7, 1, 1, 1),

            #  ГОРИЗОНТАЛЬНЫЕ КОРАБЛИ (Смотрят влево)
            "submarine_h": (0, 0, 2, 1),
            "battleship_h": (4, 2, 4, 1),
            "cruiser_h": (5, 3, 3, 1),
            "destroyer_h": (6, 4, 2, 1),
            "repairship_h": (6, 4, 2, 1),  # Берем текстуру эсминца
            "cutter_h": (6, 5, 1, 1),

            # ВЕРТИКАЛЬНЫЕ КОРАБЛИ (Смотрят вверх)
            "submarine_v": (2, 0, 1, 2),
            "battleship_v": (0, 2, 1, 4),
            "cruiser_v": (1, 2, 1, 3),
            "destroyer_v": (2, 2, 1, 2),
            "repairship_v": (2, 2, 1, 2),
            "cutter_v": (7, 5, 1, 1),


            "icon_radar": (0, icon_row, 1, 1),
            "icon_veil": (1, icon_row, 1, 1),
            "icon_salvo": (2, icon_row, 1, 1),
            "icon_repair": (3, icon_row, 1, 1),
            "icon_airstrike": (4, icon_row, 1, 1),
        }

        for name, (col, row, w_cells, h_cells) in grid_data.items():
            try:
                rect = pygame.Rect(col * cell_px, row * cell_px, w_cells * cell_px, h_cells * cell_px)

                if rect.right <= img_w and rect.bottom <= img_h:
                    sprite = self.sheet.subsurface(rect)
                    target_size = (self.cell_size * w_cells, self.cell_size * h_cells)
                    self.images[name] = pygame.transform.scale(sprite, target_size)
                    continue
                else:
                    log_assets.warning(f"Ошибка '{name}': выходит за границы атласа!")
            except Exception as e:
                log_assets.warning(f"Сбой загрузки '{name}': {e}")

            fallback = pygame.Surface((self.cell_size * w_cells, self.cell_size * h_cells))
            fallback.fill((255, 0, 255))
            if name == "veil": fallback.set_alpha(150)
            self.images[name] = fallback

        log_assets.info("Атлас загружен (Динамическая сетка)!")


    def get(self, name, fallback_size=None):
        """
        Возвращает текстуру по имени. Если не найдена - создаёт розовую заглушку.

        Args:
            name: строковый идентификатор текстуры
            fallback_size: кортеж (width, height) для заглушки (по умолчанию cell_size)

        Returns:
            pygame.Surface с текстурой или заглушкой
        """
        if name in self.images:
            return self.images[name]

        size = fallback_size if fallback_size else (self.cell_size, self.cell_size)
        fallback = pygame.Surface(size)
        fallback.fill((255, 0, 255))
        self.images[name] = fallback

        log_assets.warning(f"Текстура '{name}' не найдена, создана заглушка")
        return fallback

    def load_menu_assets(self):
        """
        Загружает специфичную графику для главного меню (фон, рамка терминала).
        Использует абсолютные пути и корректно работает с прозрачностью.
        """
        bg_path = ASSETS_DIR / "menu_bg.jpg"
        if not bg_path.exists():
            bg_path = ASSETS_DIR / "menu_bg.png"

        if bg_path.exists():
            try:
                img = pygame.image.load(str(bg_path)).convert()
                self.images["menu_bg"] = pygame.transform.scale(img, (1340, 760))
                log_assets.success("Фон меню загружен")
            except pygame.error as e:
                log_assets.error(f"Ошибка загрузки фона меню: {e}")
        else:
            log_assets.warning("Фон меню не найден")

        term_path = ASSETS_DIR / "menu_terminal.png"
        if term_path.exists():
            try:
                img = pygame.image.load(str(term_path)).convert_alpha()
                self.images["menu_terminal"] = pygame.transform.scale(img, (800, 500))
                log_assets.success("Рамка терминала загружена")
            except pygame.error as e:
                log_assets.error(f"Ошибка загрузки терминала: {e}")
        else:
            log_assets.warning("Рамка терминала не найдена")