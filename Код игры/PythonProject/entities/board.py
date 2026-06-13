import random


class Board:
    def __init__(self, size):
        self.size = size
        self.grid = [[0 for _ in range(self.size)] for _ in range(self.size)]
        self.ships = []
        self.shots = {}
        self.veiled_cells = []

    def get_ship_at(self, x, y):
        for ship in self.ships:
            if (x, y) in ship.coordinates:
                return ship
        return None

    def place_rock(self, x, y):
        if 0 <= x < self.size and 0 <= y < self.size:
            self.grid[y][x] = -1

    def can_place_ship(self, x, y, size, is_horizontal):
        if x < 0 or y < 0:
            return False
        if is_horizontal:
            if x + size > self.size or y >= self.size: return False
        else:
            if y + size > self.size or x >= self.size: return False

        for i in range(size):
            nx = x + (i if is_horizontal else 0)
            ny = y + (0 if is_horizontal else i)

            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    tx, ty = nx + dx, ny + dy
                    if 0 <= tx < self.size and 0 <= ty < self.size:
                        if self.grid[ty][tx] == 1: return False
                        if self.grid[ty][tx] == -1: return False  # Скала
                        if self.grid[ty][tx] == -2: return False  # Мина
        return True

    def add_ship(self, ship, x, y, is_horizontal):
        if not self.can_place_ship(x, y, ship.size, is_horizontal):
            return False

        coords = []
        for i in range(ship.size):
            nx = x + (i if is_horizontal else 0)
            ny = y + (0 if is_horizontal else i)
            coords.append((nx, ny))
            self.grid[ny][nx] = 1

        ship.coordinates = coords
        ship.is_horizontal = is_horizontal
        self.ships.append(ship)
        return True

    def register_shot(self, x, y):
        if (x, y) in self.shots:
            return self.shots[(x, y)]

        if self.grid[y][x] == -1:
            self.shots[(x, y)] = "ROCK"
            return "ROCK"

        if self.grid[y][x] == -2:
            self.grid[y][x] = 0
            self.shots[(x, y)] = "MINE"
            return "MINE"

        ship = self.get_ship_at(x, y)
        if ship:
            result = ship.take_damage()
            if result == "SUNK":
                for cx, cy in ship.coordinates:
                    self.shots[(cx, cy)] = "SUNK"
            else:
                self.shots[(x, y)] = result
            return result

        self.shots[(x, y)] = "MISS"
        return "MISS"

    def get_alive_ship_names(self):
        return [ship.name for ship in self.ships if not ship.is_sunk]

    def is_all_sunk(self):
        return bool(self.ships) and all(ship.is_sunk for ship in self.ships)

    def move_ship(self, old_x, old_y, new_x, new_y):
        ship = self.get_ship_at(old_x, old_y)
        if not ship or ship.is_sunk: return False

        for cx, cy in ship.coordinates:
            self.grid[cy][cx] = 0

        if self.can_place_ship(new_x, new_y, ship.size, ship.is_horizontal):
            old_coords = ship.coordinates.copy()
            coords = []
            for i in range(ship.size):
                nx = new_x + (i if ship.is_horizontal else 0)
                ny = new_y + (0 if ship.is_horizontal else i)
                coords.append((nx, ny))
                self.grid[ny][nx] = 1

            ship.coordinates = coords
            hit_shifts = []
            for old_c, new_c in zip(old_coords, coords):
                if old_c in self.shots:
                    status = self.shots.pop(old_c)
                    self.shots[new_c] = status
                    hit_shifts.append((old_c[0], old_c[1], new_c[0], new_c[1]))
            return hit_shifts if hit_shifts else True
        else:
            for cx, cy in ship.coordinates:
                self.grid[cy][cx] = 1
            return False

    def apply_veil_zone(self, top_left_x, top_left_y):
        self.veiled_cells = []
        for dy in range(4):
            for dx in range(4):
                nx, ny = top_left_x + dx, top_left_y + dy
                if 0 <= nx < self.size and 0 <= ny < self.size:
                    self.veiled_cells.append((nx, ny))

    def clear_veil(self):
        self.veiled_cells.clear()

    def apply_global_drift(self):
        hit_shifts = []
        for ship in self.ships:
            if ship.size in [1, 2] and ship.name != "Submarine" and not ship.is_sunk:
                for cx, cy in ship.coordinates:
                    self.grid[cy][cx] = 0

                directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
                random.shuffle(directions)
                moved = False
                head_x, head_y = ship.coordinates[0]

                for dx, dy in directions:
                    new_head_x = head_x + dx
                    new_head_y = head_y + dy

                    if self.can_place_ship(new_head_x, new_head_y, ship.size, ship.is_horizontal):
                        old_coords = ship.coordinates.copy()
                        new_coords = []
                        for i in range(ship.size):
                            nx = new_head_x + (i if ship.is_horizontal else 0)
                            ny = new_head_y + (0 if ship.is_horizontal else i)
                            new_coords.append((nx, ny))
                            self.grid[ny][nx] = 1

                        ship.coordinates = new_coords
                        for old_c, new_c in zip(old_coords, new_coords):
                            if old_c in self.shots:
                                status = self.shots.pop(old_c)
                                self.shots[new_c] = status
                                hit_shifts.append((old_c[0], old_c[1], new_c[0], new_c[1]))
                        moved = True
                        break

                if not moved:
                    for cx, cy in ship.coordinates:
                        self.grid[cy][cx] = 1
        return hit_shifts

    def get_segment_type(self, x, y):
        """Возвращает тип сегмента для отрисовки в UI"""
        ship = self.get_ship_at(x, y)
        if not ship: return None

        if ship.size == 1:
            return "cutter_h" if ship.is_horizontal else "cutter_v"

        idx = ship.coordinates.index((x, y))

        if ship.size == 2:
            if ship.name == "Submarine":
                if ship.is_horizontal:
                    return "sub_bow_h" if idx == 0 else "sub_stern_h"
                else:
                    return "sub_bow_v" if idx == 0 else "sub_stern_v"
            else:
                if ship.is_horizontal:
                    return "ship_bow_h" if idx == 0 else "ship_stern_h"
                else:
                    return "ship_bow_v" if idx == 0 else "ship_stern_v"

        if ship.is_horizontal:
            if idx == 0: return "ship_bow_h"
            if idx == len(ship.coordinates) - 1: return "ship_stern_h"
            return "ship_mid_h"
        else:
            if idx == 0: return "ship_bow_v"
            if idx == len(ship.coordinates) - 1: return "ship_stern_v"
            return "ship_mid_v"
