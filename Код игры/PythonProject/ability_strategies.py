"""
ability_strategies.py — Паттерн Strategy для способностей

Каждая способность — отдельный класс, инкапсулирующий:
- Логику применения (execute)
- Логику отмены с возвратом денег (cancel)
- Подсказки для курсора (get_cursor_hint)
- Состояние многошаговых способностей (Завеса)

Использование в GameController:
    self.active_strategy = VeilStrategy()
    # При клике:
    self.active_strategy.on_click(controller, x, y, is_my_board)
    # При отмене (Esc):
    self.active_strategy.cancel(controller)
"""

from abc import ABC, abstractmethod
from enums import AbilityType, ShotResult
from utils import log_game


class AbilityStrategy(ABC):
    """
    Абстрактный базовый класс для всех стратегий способностей.

    Каждая способность реализует этот интерфейс, что позволяет
    GameController работать с ними единообразно.
    """

    def __init__(self, ability_type: AbilityType):
        self.ability_type = ability_type
        self.is_completed = False

    @abstractmethod
    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        """
        Обрабатывает клик мыши во время активной способности.

        Args:
            controller: Ссылка на GameController
            x, y: Координаты клика
            is_my_board: True если клик по своему полю, False — по вражескому

        Returns:
            True если способность завершена и её нужно очистить,
            False если требует дополнительных кликов
        """
        pass

    @abstractmethod
    def cancel(self, controller) -> None:
        """
        Отменяет способность и возвращает деньги.
        Вызывается при нажатии Esc или смене стратегии.
        """
        pass

    def get_cursor_hint(self) -> str:
        """Возвращает текст подсказки для отображения в UI"""
        return f"Выберите цель для {self.ability_type.value}"

    def get_cursor_icon(self) -> str:
        """Возвращает имя иконки для курсора (если нужно)"""
        return f"icon_{self.ability_type.value.lower()}"




class RadarStrategy(AbilityStrategy):
    """
    Радар: сканирует зону 3x3 на вражеском поле.
    Одноразовая способность — сразу завершается после клика.
    """

    def __init__(self):
        super().__init__(AbilityType.RADAR)

    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        if is_my_board:
            log_game.warning("Радар применяется только на вражеском поле!")
            return False

        controller.network.send_data({
            "type": "RADAR_SCAN",
            "x": x,
            "y": y
        })

        log_game.info(f"Радар: сканирование зоны вокруг ({x}, {y})")
        return True

    def cancel(self, controller) -> None:
        ability = controller.ability_manager.shop[self.ability_type.value]
        controller.economy.money += ability.base_price
        ability.current_price = ability.base_price
        log_game.info("Радар отменён, деньги возвращены")

    def get_cursor_hint(self) -> str:
        return "🎯 Кликните на вражеское поле для сканирования 3x3"


class AirstrikeStrategy(AbilityStrategy):
    """
    Авиаудар: наносит урон крестом (5 клеток) по вражескому полю.
    Одноразовая способность.
    """

    def __init__(self):
        super().__init__(AbilityType.AIRSTRIKE)

    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        if is_my_board:
            log_game.warning("Авиаудар применяется только на вражеском поле!")
            return False

        controller.network.send_data({
            "type": "AIRSTRIKE",
            "x": x,
            "y": y
        })

        log_game.info(f"Авиаудар: бомбардировка ({x}, {y})")
        return True

    def cancel(self, controller) -> None:
        ability = controller.ability_manager.shop[self.ability_type.value]
        controller.economy.money += ability.base_price
        ability.current_price = ability.base_price
        log_game.info("Авиаудар отменён, деньги возвращены")

    def get_cursor_hint(self) -> str:
        return "💣 Кликните на вражеское поле для авиаудара (крест 5 клеток)"


class SalvoStrategy(AbilityStrategy):
    """
    Залп: даёт 3 выстрела за один ход.
    Завершается после использования всех 3 выстрелов.
    """

    def __init__(self):
        super().__init__(AbilityType.SALVO)
        self.shots_remaining = 3

    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        if is_my_board:
            log_game.warning("Залп применяется только на вражеском поле!")
            return False

        current_status = controller.enemy_board.shots.get((x, y))

        if current_status is not None and current_status not in ["PENDING", "RADAR_SHIP", "RADAR_EMPTY"]:
            log_game.warning("Эта клетка уже обстреляна!")
            return False

        controller.enemy_board.shots[(x, y)] = "PENDING"

        controller.network.send_data({
            "type": "SHOT",
            "x": x,
            "y": y,
            "is_salvo": True
        })

        self.shots_remaining -= 1
        log_game.info(f"Залп: осталось выстрелов {self.shots_remaining}")

        return self.shots_remaining <= 0

    def cancel(self, controller) -> None:
        ability = controller.ability_manager.shop[self.ability_type.value]
        controller.economy.money += ability.base_price
        ability.current_price = ability.base_price
        controller.ability_manager.salvo_shots_left = 0
        log_game.info("Залп отменён, деньги возвращены")

    def get_cursor_hint(self) -> str:
        return f"🔥 ЗАЛП: осталось выстрелов {self.shots_remaining}"


class RepairStrategy(AbilityStrategy):
    """
    Ремонт: мгновенно чинит 1 палубу первого раненого корабля.
    Завершается сразу после покупки (не требует клика).
    """

    def __init__(self):
        super().__init__(AbilityType.REPAIR)

    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        return True

    def cancel(self, controller) -> None:
        pass

    @staticmethod
    def apply(controller) -> bool:
        """
        Статический метод для немедленного применения ремонта.
        Вызывается из process_shop_click.
        """
        healed_coords = None

        for ship in controller.my_board.ships:
            if ship.health < ship.size and not ship.is_sunk:
                ship.heal()

                for cx, cy in ship.coordinates:
                    if controller.my_board.shots.get((cx, cy)) == "HIT":
                        del controller.my_board.shots[(cx, cy)]
                        healed_coords = (cx, cy)
                        break
                break

        if healed_coords:
            controller.network.send_data({
                "type": "ENEMY_REPAIRED",
                "x": healed_coords[0],
                "y": healed_coords[1]
            })
            log_game.info(f"Ремонт: починена палуба на {healed_coords}")
            return True

        log_game.warning("Ремонт: нет раненых кораблей!")
        return False


class VeilStrategy(AbilityStrategy):
    """
    Дымовая завеса: трёхшаговая способность.

    Шаг 1: Выбор зоны 4x4 на своём поле
    Шаг 2: Выбор корабля внутри зоны дыма
    Шаг 3: Выбор новой позиции для корабля (внутри дыма)

    Использует enum VeilStep для отслеживания состояния.
    """

    def __init__(self):
        super().__init__(AbilityType.VEIL)
        from enums import VeilStep
        self.step = VeilStep.SELECT_ZONE
        self.selected_ship = None
        self.veil_top_left = None

    def on_click(self, controller, x: int, y: int, is_my_board: bool) -> bool:
        if not is_my_board:
            log_game.warning("Завеса применяется только на своём поле!")
            return False

        from enums import VeilStep

        if self.step == VeilStep.SELECT_ZONE:
            controller.my_board.apply_veil_zone(x, y)
            self.veil_top_left = (x, y)
            self.step = VeilStep.SELECT_SHIP

            controller.network.send_data({
                "type": "ENEMY_VEILED",
                "x": x,
                "y": y
            })

            controller._add_system_message(
                "Дым пущен! Кликните на корабль в дыму (или мимо для отмены)."
            )
            return False

        elif self.step == VeilStep.SELECT_SHIP:
            ship = controller.my_board.get_ship_at(x, y)

            if ship and (x, y) in controller.my_board.veiled_cells:
                self.selected_ship = ship
                self.step = VeilStep.SELECT_DESTINATION

                controller._add_system_message(
                    f"Корабль {ship.name} выбран. Кликните на пустую клетку в дыму для сдвига."
                )
                return False
            else:
                self._cancel_veil(controller)
                return True

        elif self.step == VeilStep.SELECT_DESTINATION:
            old_x, old_y = self.selected_ship.coordinates[0]
            result = controller.my_board.move_ship(old_x, old_y, x, y)

            if result is not False:
                is_inside = all(
                    c in controller.my_board.veiled_cells
                    for c in self.selected_ship.coordinates
                )

                if is_inside:
                    controller._add_system_message(
                        "Корабль успешно скрытно перемещён!"
                    )

                    if isinstance(result, list) and result:
                        controller.network.send_data({
                            "type": "SYNC_DRIFT",
                            "shifts": result
                        })

                    self._finish(controller)
                    return True
                else:
                    controller.my_board.move_ship(x, y, old_x, old_y)
                    controller._add_system_message(
                        "Ошибка: Корабль торчит из дыма! Выберите другую клетку."
                    )
                    return False
            else:
                controller._add_system_message(
                    "Ошибка: Нет места по правилу 3x3."
                )
                return False

        return False

    def cancel(self, controller) -> None:
        """Отменяет завесу на любом этапе"""
        self._cancel_veil(controller)
        ability = controller.ability_manager.shop[self.ability_type.value]
        controller.economy.money += ability.base_price
        ability.current_price = ability.base_price
        log_game.info("Завеса отменена, деньги возвращены")

    def _cancel_veil(self, controller) -> None:
        """Внутренний метод: сброс состояния завесы без возврата денег"""
        controller.my_board.clear_veil()
        self.selected_ship = None
        self.veil_top_left = None
        from enums import VeilStep
        self.step = VeilStep.SELECT_ZONE

    def _finish(self, controller) -> None:
        """Завершает завесу после успешного перемещения"""
        controller.my_board.clear_veil()
        self.selected_ship = None
        self.veil_top_left = None

    def get_cursor_hint(self) -> str:
        from enums import VeilStep

        hints = {
            VeilStep.SELECT_ZONE: "💨 Кликните на своё поле для создания дыма 4x4",
            VeilStep.SELECT_SHIP: "🚢 Кликните на корабль внутри дыма",
            VeilStep.SELECT_DESTINATION: "➡️ Кликните на пустую клетку в дыму для сдвига",
        }
        return hints.get(self.step, "Выберите цель")


class StrategyFactory:
    """
    Фабрика для создания стратегий по типу способности.

    Использование:
        strategy = StrategyFactory.create(AbilityType.RADAR)
    """

    _registry = {
        AbilityType.RADAR: RadarStrategy,
        AbilityType.AIRSTRIKE: AirstrikeStrategy,
        AbilityType.SALVO: SalvoStrategy,
        AbilityType.REPAIR: RepairStrategy,
        AbilityType.VEIL: VeilStrategy,
    }

    @classmethod
    def create(cls, ability_type: AbilityType) -> AbilityStrategy:
        """
        Создаёт экземпляр стратегии по типу способности.

        Args:
            ability_type: Тип способности из AbilityType enum

        Returns:
            Экземпляр соответствующей стратегии

        Raises:
            ValueError: Если тип способности неизвестен
        """
        strategy_class = cls._registry.get(ability_type)
        if strategy_class is None:
            raise ValueError(f"Неизвестный тип способности: {ability_type}")

        return strategy_class()

    @classmethod
    def create_from_string(cls, ability_name: str) -> AbilityStrategy:
        """
        Создаёт стратегию по строковому имени способности.
        Удобно для совместимости со старым кодом.
        """
        try:
            ability_type = AbilityType(ability_name)
            return cls.create(ability_type)
        except ValueError:
            raise ValueError(f"Неизвестная способность: {ability_name}")