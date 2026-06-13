"""
utils.py — Утилиты общего назначения

Содержит:
- Функции для работы с абсолютными путями (BASE_DIR)
- Валидацию IP-адресов
- Логирование с метками времени
- Форматирование вывода
"""

import os
import re
import time
import socket
from pathlib import Path
import sys


if getattr(sys, 'frozen', False):
    ROOT_DIR = Path(sys.executable).parent
else:
    ROOT_DIR = Path(__file__).resolve().parent

# Получаем абсолютный путь к корню проекта независимо от места запуска
BASE_DIR = Path(__file__).parent.resolve()
ASSETS_DIR = ROOT_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
MUSIC_DIR = ASSETS_DIR / "music"
STICKERS_DIR = ASSETS_DIR / "stickers"
SPRITESHEET_PATH = ASSETS_DIR / "spritesheet.png"
MENU_BG_PATH = ASSETS_DIR / "menu_bg.jpg"
MENU_TERMINAL_PATH = ASSETS_DIR / "menu_terminal.png"
PROFILE_FILE = BASE_DIR / "profile.json"


def get_asset_path(*path_parts) -> str:
    """
    Возвращает абсолютный путь к ресурсу.

    Пример:
        get_asset_path("music", "menu", "track1.mp3")
        -> "/absolute/path/to/project/assets/music/menu/track1.mp3"
    """
    return str(ASSETS_DIR.joinpath(*path_parts))


def get_font_path(filename: str = "pixel_font.ttf") -> str:
    """Возвращает путь к шрифту"""
    return str(FONTS_DIR / filename)


def is_valid_ipv4(ip: str) -> bool:
    """
    Проверяет корректность IPv4-адреса.

    Args:
        ip: Строка с IP-адресом

    Returns:
        True если валидный IPv4, False иначе

    Примеры:
        is_valid_ipv4("192.168.1.1") -> True
        is_valid_ipv4("256.1.1.1")   -> False
        is_valid_ipv4("abc")         -> False
    """
    if not ip or not isinstance(ip, str):
        return False

    pattern = r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$"
    match = re.match(pattern, ip.strip())

    if not match:
        return False

    for octet in match.groups():
        if not 0 <= int(octet) <= 255:
            return False

    return True


def is_valid_port(port: int) -> bool:
    """Проверяет корректность номера порта (1-65535)"""
    return isinstance(port, int) and 1 <= port <= 65535


def get_local_ip() -> str:
    """
    Получает локальный IP-адрес компьютера.
    Используется для отображения в меню хоста.

    Returns:
        Локальный IP или "127.0.0.1" при ошибке
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class Logger:
    """
    Простой логгер с цветным выводом и метками времени.

    Использование:
        log = Logger("NETWORK")
        log.info("Сервер запущен")
        log.warning("Порт занят")
        log.error("Ошибка подключения")
    """

    COLORS = {
        "RESET": "\033[0m",
        "RED": "\033[91m",
        "GREEN": "\033[92m",
        "YELLOW": "\033[93m",
        "BLUE": "\033[94m",
        "MAGENTA": "\033[95m",
        "CYAN": "\033[96m",
        "WHITE": "\033[97m",
    }

    def __init__(self, module_name: str, color: str = "WHITE"):
        self.module_name = module_name.upper()
        self.color = self.COLORS.get(color.upper(), self.COLORS["WHITE"])

    def _format_message(self, level: str, msg: str) -> str:
        """Форматирует сообщение с меткой времени"""
        timestamp = time.strftime("%H:%M:%S")
        return f"[{timestamp}] [{self.module_name}] [{level}] {msg}"

    def info(self, msg: str):
        """Информационное сообщение (зелёный)"""
        formatted = self._format_message("INFO", msg)
        print(f"{self.COLORS['GREEN']}{formatted}{self.COLORS['RESET']}")

    def warning(self, msg: str):
        """Предупреждение (жёлтый)"""
        formatted = self._format_message("WARN", msg)
        print(f"{self.COLORS['YELLOW']}{formatted}{self.COLORS['RESET']}")

    def error(self, msg: str):
        """Ошибка (красный)"""
        formatted = self._format_message("ERROR", msg)
        print(f"{self.COLORS['RED']}{formatted}{self.COLORS['RESET']}")

    def debug(self, msg: str):
        """Отладочное сообщение (серый)"""
        formatted = self._format_message("DEBUG", msg)
        print(f"{self.COLORS['WHITE']}{formatted}{self.COLORS['RESET']}")

    def success(self, msg: str):
        """Успешная операция (голубой)"""
        formatted = self._format_message("OK", msg)
        print(f"{self.COLORS['CYAN']}{formatted}{self.COLORS['RESET']}")


# Создаём предопределённые логгеры для разных модулей
log_network = Logger("NETWORK", "BLUE")
log_game = Logger("GAME", "GREEN")
log_assets = Logger("ASSETS", "MAGENTA")
log_music = Logger("MUSIC", "CYAN")
log_profile = Logger("PROFILE", "YELLOW")
log_parser = Logger("PARSER", "RED")


def is_valid_coordinates(x: int, y: int, board_size: int) -> bool:
    """
    Проверяет, находятся ли координаты в пределах игрового поля.

    Args:
        x: Координата X
        y: Координата Y
        board_size: Размер поля (NxN)

    Returns:
        True если координаты валидны
    """
    return (isinstance(x, int) and isinstance(y, int) and
            0 <= x < board_size and 0 <= y < board_size)


def get_neighbors(x: int, y: int, board_size: int, include_diagonal: bool = True) -> list:
    """
    Возвращает список координат соседних клеток.

    Args:
        x, y: Координаты центральной клетки
        board_size: Размер поля
        include_diagonal: Включать ли диагональных соседей

    Returns:
        Список кортежей (nx, ny)
    """
    neighbors = []

    if include_diagonal:
        # Все 8 соседей (квадрат 3x3 без центра)
        directions = [(-1, -1), (-1, 0), (-1, 1),
                      (0, -1), (0, 1),
                      (1, -1), (1, 0), (1, 1)]
    else:
        # Только 4 соседа (крест)
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    for dx, dy in directions:
        nx, ny = x + dx, y + dy
        if is_valid_coordinates(nx, ny, board_size):
            neighbors.append((nx, ny))

    return neighbors


def truncate_string(s: str, max_length: int, suffix: str = "...") -> str:
    """Обрезает строку до указанной длины с добавлением суффикса"""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


def format_money(amount: int) -> str:
    """Форматирует число как денежную сумму (например, 1000 -> "1 000$")"""
    return f"{amount:,}$".replace(",", " ")


def format_time(seconds: int) -> str:
    """Форматирует секунды в MM:SS"""
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes:02d}:{secs:02d}"