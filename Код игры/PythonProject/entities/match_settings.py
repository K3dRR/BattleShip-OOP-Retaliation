"""
match_settings.py - Конфигурация матча

Содержит:
- Размер 2D-матрицы (board_size)
- Стартовый баланс и награды
- Пресет сущностей для расстановки (ships_to_place)

Автоматически подбирает флот под размер матрицы, если пресет не задан явно.
"""


MAX_SEGMENTS_BY_SIZE = {
    8: 10,    # Маленькая карта
    12: 20,   # Средняя карта
    16: 30,   # Большая карта
}


class MatchSettings:
    def __init__(
        self,
        board_size=12,
        start_money=1000,
        reward_hit=50,
        reward_sunk=150,
        streak_bonus=200,
        ships_preset=None
    ):
        self.board_size = board_size
        self.start_money = start_money
        self.reward_hit = reward_hit
        self.reward_sunk = reward_sunk
        self.streak_bonus = streak_bonus

        if ships_preset is None:
            self.ships_to_place = self._get_default_preset(board_size)
        else:
            self.ships_to_place = ships_preset

        self.validate_fleet()

    def _get_default_preset(self, board_size):
        """Возвращает стандартный пресет для заданного размера матрицы"""
        if board_size <= 8:
            return ["Battleship", "Submarine", "Submarine", "Cutter", "Cutter"]
        elif board_size <= 14:
            return [
                "Battleship", "Cruiser", "Destroyer", "Destroyer",
                "Submarine", "RepairShip",
                "Cutter", "Cutter", "Cutter", "Cutter"
            ]
        else:
            return [
                "Battleship", "Battleship", "Cruiser", "Cruiser",
                "Destroyer", "Destroyer",
                "Submarine", "Submarine", "RepairShip", "RepairShip",
                "Cutter", "Cutter", "Cutter", "Cutter", "Cutter"
            ]

    def validate_fleet(self):
        """
        Проверяет, что суммарное количество сегментов не превышает допустимый лимит.
        Предотвращает баги, когда пресет содержит слишком много сущностей.
        """
        size_map = {
            "Battleship": 4, "Cruiser": 3,
            "Destroyer": 2, "Submarine": 2, "RepairShip": 2,
            "Cutter": 1
        }

        total_segments = sum(size_map.get(name, 1) for name in self.ships_to_place)
        total_cells = self.board_size * self.board_size
        max_allowed = int(total_cells * 0.25)  # Не более 25% поля

        if total_segments > max_allowed:
            print(
                f"[SETTINGS] ВНИМАНИЕ: Флот слишком большой! "
                f"Сегментов: {total_segments}, лимит: {max_allowed}. "
                f"Игра может быть несбалансированной."
            )

    def to_dict(self):
        """Сериализация для передачи по сети"""
        return {
            "board_size": self.board_size,
            "start_money": self.start_money,
            "reward_hit": self.reward_hit,
            "reward_sunk": self.reward_sunk,
            "streak_bonus": self.streak_bonus,
            "ships_to_place": self.ships_to_place
        }

    @classmethod
    def from_dict(cls, data):
        """Десериализация из сетевого пакета"""
        return cls(
            board_size=data.get("board_size", 12),
            start_money=data.get("start_money", 1000),
            reward_hit=data.get("reward_hit", 50),
            reward_sunk=data.get("reward_sunk", 150),
            streak_bonus=data.get("streak_bonus", 200),
            ships_preset=data.get("ships_to_place")
        )

    def __repr__(self):
        return (
            f"<MatchSettings board={self.board_size}x{self.board_size} "
            f"entities={len(self.ships_to_place)}>"
        )