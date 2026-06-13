"""
enums.py — Централизованные перечисления для проекта «Морской Бой: Возмездие ООП»

Этот файл содержит все Enum-классы, которые используются по всему проекту.
Преимущества:
- Автодополнение в IDE (VSCode, PyCharm)
- Защита от опечаток ("HIT" vs "Hit" vs "hit")
- Единая точка изменения констант
- Типизация через mypy
"""

from enum import Enum, auto


class GameState(str, Enum):
    """Состояния игрового процесса"""
    LOBBY = "LOBBY"  # Ожидание подключения второго игрока
    PLACEMENT = "PLACEMENT"  # Расстановка кораблей
    PLAYING = "PLAYING"  # Активная фаза боя
    GAME_OVER = "GAME_OVER"  # Игра окончена

    def __str__(self):
        return self.value


class ShotResult(str, Enum):
    """Результаты выстрела по клетке"""
    MISS = "MISS"  # Промах (пустая вода)
    HIT = "HIT"  # Попадание в корабль
    ARMOR_HIT = "ARMOR_HIT"  # Попадание в броню (Линкор)
    SUNK = "SUNK"  # Корабль потоплен
    ROCK = "ROCK"  # Попадание в скалу/риф
    MINE = "MINE"  # Подрыв на мине
    PENDING = "PENDING"  # Ожидание ответа от сервера
    def __str__(self):
        return self.value

    @classmethod
    def is_hit(cls, result: str) -> bool:
        """Проверяет, является ли результат попаданием (для экономики)"""
        return result in (cls.HIT.value, cls.ARMOR_HIT.value, cls.SUNK.value)


class AbilityType(str, Enum):
    """Типы способностей из магазина"""
    RADAR = "RADAR"  # Сканирование 3x3
    VEIL = "VEIL"  # Дымовая завеса 4x4
    SALVO = "SALVO"  # Залп (3 выстрела)
    REPAIR = "REPAIR"  # Ремонт 1 палубы
    AIRSTRIKE = "AIRSTRIKE"  # Авиаудар крестом

    def __str__(self):
        return self.value


class PacketType(str, Enum):
    """Типы сетевых пакетов"""
    # Синхронизация лобби
    CONNECT_SYNC = "CONNECT_SYNC"
    LOBBY_RULES = "LOBBY_RULES"
    PROFILE_SYNC = "PROFILE_SYNC"
    READY = "READY"

    # Игровые действия
    SHOT = "SHOT"
    SHOT_RESULT = "SHOT_RESULT"
    PASS_TURN = "PASS_TURN"

    # Коммуникация
    CHAT = "CHAT"

    # Способности
    RADAR_SCAN = "RADAR_SCAN"
    RADAR_RESULT = "RADAR_RESULT"
    AIRSTRIKE = "AIRSTRIKE"
    ENEMY_REPAIRED = "ENEMY_REPAIRED"
    ENEMY_VEILED = "ENEMY_VEILED"

    # События и синхронизация
    GAME_OVER = "GAME_OVER"
    RANDOM_EVENT = "RANDOM_EVENT"
    SYNC_DRIFT = "SYNC_DRIFT"

    # Heartbeat (пинг)
    PING = "PING"
    PONG = "PONG"

    def __str__(self):
        return self.value


class EventType(str, Enum):
    """Типы случайных событий"""
    MINE = "MINE"  # Дрейфующая мина
    DRIFT = "DRIFT"  # Течение (сдвиг кораблей)

    def __str__(self):
        return self.value


class ShipType(str, Enum):
    """Типы кораблей"""
    BATTLESHIP = "Battleship"
    CRUISER = "Cruiser"
    DESTROYER = "Destroyer"
    SUBMARINE = "Submarine"
    REPAIR_SHIP = "RepairShip"
    CUTTER = "Cutter"

    def __str__(self):
        return self.value


class VeilStep(int, Enum):
    """Этапы применения дымовой завесы"""
    INACTIVE = 0  # Способность не активна
    SELECT_ZONE = 1  # Выбор зоны 4x4
    SELECT_SHIP = 2  # Выбор корабля внутри дыма
    SELECT_DESTINATION = 3  # Выбор новой позиции

    def __int__(self):
        return self.value


class GridCell(int, Enum):
    """Типы клеток на игровом поле"""
    EMPTY = 0  # Пустая вода
    SHIP = 1  # Корабль
    ROCK = -1  # Скала/риф
    MINE = -2  # Дрейфующая мина

    def __int__(self):
        return self.value