"""
profile_manager.py - Менеджер persistent-данных пользователя

Отвечает за чтение и запись JSON-файла с базовой статистикой и настройками (никнейм, аватар).
Использует абсолютные пути через utils.py и защищён от повреждения файла (битый JSON).

Ключевые улучшения:
- Абсолютный путь к файлу (PROFILE_FILE)
- Автоматический сброс к дефолту и перезапись при JSONDecodeError (защищает от KeyError в UI)
- Интеграция с log_profile
- Нейтральная терминология в комментариях
"""

import json
import os
from utils import PROFILE_FILE, log_profile


class ProfileManager:
    def __init__(self, filename=None):
        self.filename = str(filename) if filename else str(PROFILE_FILE)

        self.data = {
            "nickname": "Капитан",
            "avatar": "1.png",
            "matches_played": 0,
            "wins": 0
        }
        self.load()

    def load(self):
        """
        Загружает данные из JSON-файла.
        Если файл повреждён (невалидный JSON), сбрасывает состояние к дефолту
        и принудительно перезаписывает файл, чтобы предотвратить KeyError в UI-слое.
        """
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    self.data.update(loaded_data)
                    log_profile.success("Данные пользователя успешно загружены.")
            except json.JSONDecodeError as e:
                log_profile.error(f"Файл повреждён (битый JSON). Сброс к базовым значениям: {e}")
                self.save()
            except Exception as e:
                log_profile.error(f"Непредвиденная ошибка при чтении: {e}")
                self.save()
        else:
            log_profile.info("Файл профиля не найден. Инициализация базовых значений.")
            self.save()

    def save(self):
        """Сериализует текущее состояние словаря data в JSON-файл."""
        try:
            os.makedirs(os.path.dirname(self.filename), exist_ok=True)

            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            log_profile.error(f"Не удалось сохранить данные на диск: {e}")

    def add_match_result(self, is_win):
        """
        Инкрементирует счётчики завершённых сессий и сохраняет изменения.

        Args:
            is_win: булево значение, указывающее на успешное завершение (победу)
        """
        self.data["matches_played"] += 1
        if is_win:
            self.data["wins"] += 1
        self.save()