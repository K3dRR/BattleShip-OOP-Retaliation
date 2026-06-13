"""
ship.py - Модуль сущностей (entities) для размещения на 2D-матрице

Каждая сущность имеет:
- size: количество занимаемых сегментов (палуб)
- health: текущее количество активных сегментов
- armor: защитный слой (игнорирует первые N запросов)
- coordinates: список координат сегментов
- is_horizontal: ориентация на сетке

Фабрика create_entity_by_name() создаёт экземпляры по строковому идентификатору.
"""


class Entity:
    """Базовый класс для всех размещаемых на сетке объектов"""

    def __init__(self, name, size):
        self.name = name
        self.size = size
        self.health = size
        self.coordinates = []
        self.is_horizontal = True
        self.is_sunk = False  # Флаг полной деактивации
        self.armor = 0

    def take_damage(self):
        """
        Обрабатывает входящий запрос к сегменту.
        Возвращает строковый статус результата.
        """
        if self.armor > 0:
            self.armor -= 1
            return "ARMOR_HIT"

        self.health -= 1
        if self.health <= 0:
            self.is_sunk = True
            return "SUNK"

        return "HIT"

    def heal(self):
        """Восстанавливает один сегмент, если объект повреждён, но не деактивирован"""
        if self.health < self.size and not self.is_sunk:
            self.health += 1
            return True
        return False

    def __repr__(self):
        status = "deactivated" if self.is_sunk else f"hp={self.health}/{self.size}"
        return f"<Entity {self.name} {status}>"



class BattleshipEntity(Entity):
    def __init__(self):
        super().__init__("Battleship", 4)
        self.armor = 0


class CruiserEntity(Entity):
    def __init__(self):
        super().__init__("Cruiser", 3)


class DestroyerEntity(Entity):
    def __init__(self):
        super().__init__("Destroyer", 2)


class SubmarineEntity(Entity):
    def __init__(self):
        super().__init__("Submarine", 2)


class RepairShipEntity(Entity):
    def __init__(self):
        super().__init__("RepairShip", 2)


class CutterEntity(Entity):
    def __init__(self):
        super().__init__("Cutter", 1)



ENTITY_REGISTRY = {
    "Battleship": BattleshipEntity,
    "Cruiser": CruiserEntity,
    "Destroyer": DestroyerEntity,
    "Submarine": SubmarineEntity,
    "RepairShip": RepairShipEntity,
    "Cutter": CutterEntity,
}


def create_entity_by_name(name):
    """
    Фабричный метод для создания экземпляра по строковому идентификатору.

    ВАЖНО: при неизвестном имени выбрасывает ValueError, чтобы разработчик
    сразу узнал об ошибке в конфигурации, а не получил молча CutterEntity.

    Args:
        name: строковый идентификатор сущности

    Returns:
        Экземпляр соответствующего класса Entity

    Raises:
        ValueError: если имя не зарегистрировано в ENTITY_REGISTRY
    """
    entity_class = ENTITY_REGISTRY.get(name)
    if entity_class is None:
        available = ", ".join(ENTITY_REGISTRY.keys())
        raise ValueError(
            f"Unknown entity type: '{name}'. "
            f"Available types: {available}. "
            f"Проверьте entities/match_settings.py"
        )
    return entity_class()


create_ship_by_name = create_entity_by_name