"""
music_manager.py - Менеджер аудио-контекстов

Управляет фоновым воспроизведением, переключением плейлистов в зависимости
от состояния приложения и обработкой событий завершения треков.

Ключевые улучшения:
- Интеграция с utils.py (абсолютные пути, логгер)
- Защита от спама переключений (debounce/cooldown)
- Безопасный ID события (USEREVENT + 10)
- Автопропуск битых файлов без краша
- Нейтральная терминология в комментариях
"""

import pygame
import os
import time
from utils import MUSIC_DIR, log_music


TRACK_END_EVENT = pygame.USEREVENT + 10


class MusicManager:
    def __init__(self):
        self.playlists = {
            "MENU": [],
            "LOBBY": [],
            "PLAYING": []
        }
        self.current_playlist = []
        self.current_index = 0
        self.current_state = None
        self.is_paused = False
        self.volume = 0.3
        self.current_track_name = "None"

        self._last_switch_time = 0.0
        self._switch_cooldown = 0.6  # секунды

        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.set_volume(self.volume)
        pygame.mixer.music.set_endevent(TRACK_END_EVENT)

        self._load_all_tracks()

    def _load_all_tracks(self):
        """Сканирует директории и заполняет словари плейлистов."""
        folders = {
            "MENU": "menu",
            "LOBBY": "lobby",
            "PLAYING": "game"
        }

        log_music.info(f"Сканирование директории аудио: {MUSIC_DIR}")

        for state, folder_name in folders.items():
            folder_path = MUSIC_DIR / folder_name
            if folder_path.exists() and folder_path.is_dir():
                files_found = 0
                for file in folder_path.iterdir():
                    if file.is_file() and file.suffix.lower() in ('.mp3', '.ogg', '.wav'):
                        self.playlists[state].append(str(file))
                        files_found += 1

                if files_found > 0:
                    log_music.success(f"Загружено {files_found} треков для контекста: {state}")
                else:
                    log_music.warning(f"Папка '{folder_name}' пуста или не содержит поддерживаемых форматов.")
            else:
                log_music.warning(f"Директория не найдена: {folder_path}")

    def switch_state(self, new_state):
        """Переключает аудио-контекст в зависимости от состояния приложения."""
        state_mapping = {
            "PLACEMENT": "LOBBY",
            "GAME_OVER": "MENU"
        }
        audio_state = state_mapping.get(new_state, new_state)

        current_time = time.time()
        if current_time - self._last_switch_time < self._switch_cooldown:
            return
        self._last_switch_time = current_time

        if self.current_state == audio_state:
            return

        self.current_state = audio_state
        pygame.mixer.music.fadeout(500)

        if audio_state not in self.playlists or not self.playlists[audio_state]:
            self.current_playlist = []
            log_music.info(f"Нет доступных треков для контекста: {audio_state}. Воспроизведение остановлено.")
            return

        self.current_playlist = self.playlists[audio_state]
        self.current_index = 0
        self._play_current()

    def _play_current(self):
        """Загружает и запускает текущую дорожку из активного плейлиста."""
        if not self.current_playlist:
            return

        track_path = self.current_playlist[self.current_index]
        try:
            pygame.mixer.music.load(track_path)
            pygame.mixer.music.play()
            self.is_paused = False
            self.current_track_name = os.path.splitext(os.path.basename(track_path))[0]
            log_music.info(f"Воспроизведение: {self.current_track_name}")
        except pygame.error as e:
            log_music.error(f"Ошибка загрузки трека {track_path}: {e}")
            self.next_track()

    def next_track(self):
        """Переключает на следующую дорожку (циклично)."""
        if not self.current_playlist:
            return
        self.current_index = (self.current_index + 1) % len(self.current_playlist)
        self._play_current()

    def prev_track(self):
        """Переключает на предыдущую дорожку (циклично)."""
        if not self.current_playlist:
            return
        self.current_index = (self.current_index - 1) % len(self.current_playlist)
        self._play_current()

    def toggle_pause(self):
        """Переключает состояние паузы."""
        if not self.current_playlist:
            return
        if self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
        else:
            pygame.mixer.music.pause()
            self.is_paused = True

    def process_event(self, event):
        """Обрабатывает события Pygame, включая завершение дорожки."""
        if event.type == TRACK_END_EVENT:
            self.next_track()