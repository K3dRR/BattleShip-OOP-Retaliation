from enums import ShotResult

class EconomyManager:
    def __init__(self, settings):
        self.money = settings.start_money
        self.reward_hit = settings.reward_hit
        self.reward_sunk = settings.reward_sunk
        self.streak_bonus = settings.streak_bonus
        self.current_streak = 0

    def can_afford(self, amount):
        return self.money >= amount

    def spend(self, amount):
        if self.can_afford(amount):
            self.money -= amount
            return True
        return False

    def process_shot_result(self, result):
        if result in [ShotResult.HIT.value, ShotResult.ARMOR_HIT.value]:
            self.money += self.reward_hit
            self._increment_streak()
        elif result == ShotResult.SUNK.value:
            self.money += self.reward_hit + self.reward_sunk
            self._increment_streak()
        else:
            self.current_streak = 0

    def _increment_streak(self):
        self.current_streak += 1
        if self.current_streak >= 3:
            self.money += self.streak_bonus
            self.current_streak = 0