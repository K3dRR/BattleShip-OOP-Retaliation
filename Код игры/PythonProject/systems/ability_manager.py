"""
ability_manager.py - Менеджер магазина специальных действий

Управляет:
- Словарём доступных действий с их ценами и требованиями
- Активным действием (active_ability)
- Счётчиком залпа (salvo_shots_left)

Интегрируется с ability_strategies.py через StrategyFactory.
"""

from ability_strategies import StrategyFactory
from enums import AbilityType


class Ability:
    """Базовый класс описания действия в магазине"""

    def __init__(self, name, base_price, required_ship=None):
        self.name = name
        self.base_price = base_price
        self.current_price = base_price
        self.required_ship = required_ship

    def increment_price(self):
        """Повышает стоимость на 20% от базовой цены после использования"""
        self.current_price += int(self.base_price * 0.20)

    def reset_price(self):
        """Возвращает цену к базовой (при отмене без использования)"""
        self.current_price = self.base_price




class RadarAbility(Ability):
    def __init__(self):
        super().__init__(AbilityType.RADAR.value, 300, required_ship="Submarine")


class SalvoAbility(Ability):
    def __init__(self):
        super().__init__(AbilityType.SALVO.value, 500, required_ship="Battleship")


class RepairAbility(Ability):
    def __init__(self):
        super().__init__(AbilityType.REPAIR.value, 600, required_ship=None)


class VeilAbility(Ability):
    def __init__(self):
        super().__init__(AbilityType.VEIL.value, 400, required_ship="Destroyer")


class AirstrikeAbility(Ability):
    def __init__(self):
        super().__init__(AbilityType.AIRSTRIKE.value, 800, required_ship="Cruiser")



class AbilityManager:
    def __init__(self):
        self.shop = {
            AbilityType.RADAR.value: RadarAbility(),
            AbilityType.SALVO.value: SalvoAbility(),
            AbilityType.REPAIR.value: RepairAbility(),
            AbilityType.VEIL.value: VeilAbility(),
            AbilityType.AIRSTRIKE.value: AirstrikeAbility(),
        }
        self.active_ability = None
        self.salvo_shots_left = 0

    def get_price(self, name):
        """Возвращает текущую цену действия"""
        if name in self.shop:
            return self.shop[name].current_price
        return 9999

    def can_use_ability(self, name, alive_entity_names):
        """
        Проверяет, доступно ли действие:
        - Существует ли оно в магазине
        - Жива ли необходимая сущность (если требуется)
        """
        ability = self.shop.get(name)
        if not ability:
            return False

        if ability.required_ship is None:
            return True

        return ability.required_ship in alive_entity_names

    def try_buy_ability(self, name, economy_manager, alive_entity_names):
        """
        Пытается купить действие.
        Возвращает True при успешной покупке, False иначе.
        """
        if not self.can_use_ability(name, alive_entity_names):
            return False

        price = self.get_price(name)
        if economy_manager.spend(price):
            self.shop[name].increment_price()
            self.active_ability = name

            if name == AbilityType.SALVO.value:
                self.salvo_shots_left = 3

            return True
        return False

    def clear_active_ability(self):
        """Сбрасывает выбранное действие после применения"""
        self.active_ability = None
        self.salvo_shots_left = 0

    def create_active_strategy(self):
        """
        Создаёт объект-стратегию для активного действия.
        Используется в GameController для делегирования кликов.
        """
        if not self.active_ability:
            return None

        try:
            return StrategyFactory.create_from_string(self.active_ability)
        except ValueError as e:
            print(f"[ABILITY] Не удалось создать стратегию: {e}")
            return None

    def refund_active_ability(self, economy_manager):
        """
        Возвращает деньги за активное действие при его отмене.
        ВАЖНО: возвращает BASE цену (без наценки), чтобы не было эксплойта.
        """
        if not self.active_ability:
            return False

        ability = self.shop.get(self.active_ability)
        if ability:
            economy_manager.money += ability.base_price
            ability.reset_price()

        self.clear_active_ability()
        return True