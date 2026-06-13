"""
ui_elements.py - Базовые интерактивные компоненты интерфейса

Содержит универсальные виджеты, которые могут использоваться как в меню,
так и в игровом интерфейсе:
- Button: интерактивная кнопка с эффектом наведения
- InputField: текстовое поле для ввода данных с поддержкой ограничений

Примечание: класс MenuManager удалён, так как его логика полностью 
дублируется в menu.py (MainMenu).
"""

import pygame
from settings import COLOR_GRID


class Button:
    """
    Универсальная интерактивная кнопка.

    Поддерживает:
    - Визуальную обратную связь при наведении (hover)
    - Обработку кликов мыши
    - Кастомный шрифт и текст
    """

    def __init__(self, x, y, width, height, text, font):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.is_hovered = False

    def draw(self, screen):
        """Отрисовывает кнопку с учётом состояния наведения."""
        # Цвета меняются при наведении курсора
        bg_color = (70, 100, 130) if self.is_hovered else (40, 40, 50)
        border_color = (230, 190, 40) if self.is_hovered else COLOR_GRID
        text_color = (255, 255, 255) if self.is_hovered else (200, 200, 200)

        # Фон и рамка
        pygame.draw.rect(screen, bg_color, self.rect, border_radius=8)
        pygame.draw.rect(screen, border_color, self.rect, 2, border_radius=8)

        # Текст по центру
        text_surf = self.font.render(self.text, False, text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def handle_event(self, event):
        """
        Обрабатывает события мыши.

        Returns:
            True если был совершён клик по кнопке, иначе False.
        """
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_hovered:
                return True

        return False


class InputField:
    """
    Текстовое поле для ввода данных (имя пользователя, IP-адрес и т.д.).

    Поддерживает:
    - Мигающий курсор при активации
    - Placeholder (текст-подсказку)
    - Ограничение максимальной длины
    - Фильтрацию разрешённых символов (например, только цифры и точки для IP)
    """

    def __init__(self, x, y, width, height, font, placeholder="",
                 max_length=30, allowed_chars=None):
        """
        Args:
            x, y, width, height: геометрия поля
            font: объект шрифта pygame
            placeholder: текст-подсказка, когда поле пустое
            max_length: максимальное количество символов
            allowed_chars: строка с разрешёнными символами. 
                          Если None, разрешены любые печатные символы.
        """
        self.rect = pygame.Rect(x, y, width, height)
        self.font = font
        self.text = ""
        self.placeholder = placeholder
        self.active = False
        self.max_length = max_length
        self.allowed_chars = allowed_chars

    def draw(self, screen):
        """Отрисовывает поле ввода с текстом и курсором."""
        bg_color = (40, 40, 50) if self.active else (25, 25, 30)
        pygame.draw.rect(screen, bg_color, self.rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_GRID, self.rect, 2, border_radius=8)

        # Мигающий курсор (мигает каждые 500мс)
        cursor = "|" if self.active and pygame.time.get_ticks() % 1000 < 500 else ""
        display_text = self.text + cursor

        # Если поле пустое и неактивное - показываем placeholder
        if not self.text and not self.active:
            surf = self.font.render(self.placeholder, False, (100, 100, 100))
        else:
            surf = self.font.render(display_text, False, (255, 255, 255))

        # Вертикальное центрирование текста
        text_y = self.rect.y + (self.rect.height // 2) - (surf.get_height() // 2)

        # Ограничиваем область отрисовки шириной прямоугольника (минус отступы)
        visible_rect = pygame.Rect(0, 0, self.rect.width - 20, surf.get_height())
        if surf.get_width() > visible_rect.width:
            visible_rect.x = surf.get_width() - visible_rect.width  # Сдвигаем "камеру" в конец текста

        screen.blit(surf, (self.rect.x + 10, text_y), visible_rect)

    def handle_event(self, event):
        """
        Обрабатывает клавиатурный ввод и клики мыши.

        Returns:
            Введённый текст при нажатии Enter, иначе None.
        """
        # Активация/деактивация по клику мыши
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)

        # Обработка клавиш
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]

            elif event.key == pygame.K_RETURN:
                self.active = False
                return self.text

            elif event.key == pygame.K_ESCAPE:
                self.active = False

            else:
                char = event.unicode
                # Проверяем, что символ печатный и не превышен лимит
                if char.isprintable() and len(self.text) < self.max_length:
                    # Если задан фильтр символов - проверяем соответствие
                    if self.allowed_chars is None or char in self.allowed_chars:
                        self.text += char

        return None

    def clear(self):
        """Очищает содержимое поля."""
        self.text = ""