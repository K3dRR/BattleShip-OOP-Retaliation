import socket
import json
import threading
import queue
from utils import log_network


class NetworkConnection:
    def __init__(self, port=5555):
        self.socket = None
        self.conn = None
        self.is_server = False
        self.is_connected = False
        self.port = port

        self.packet_queue = queue.Queue()

        self._send_lock = threading.Lock()

    def start_server(self, host='0.0.0.0'):
        self.is_server = True
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)


        try:
            self.socket.bind((host, self.port))
            self.socket.listen(1)
            log_network.info(f"Сервер запущен на порту {self.port}. Ожидание оппонента...")

            thread = threading.Thread(target=self._accept_connection, daemon=True)
            thread.start()
            return True
        except Exception as e:
            log_network.error(f"Ошибка запуска сервера: {e}")
            return False

    def connect_to_server(self, host='127.0.0.1'):
        self.is_server = False
        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.conn.settimeout(5.0)

        try:
            log_network.info(f"Подключение к {host}:{self.port}...")
            self.conn.connect((host, self.port))

            self.conn.settimeout(None)

            self.is_connected = True
            log_network.success("Успешно подключено!")

            thread = threading.Thread(target=self._receive_loop, daemon=True)
            thread.start()
            return True
        except Exception as e:
            log_network.error(f"Не удалось подключиться: {e}")
            return False

    def _accept_connection(self):
        print("[NETWORK] Поток приема запущен, жду подключения...", flush=True)
        try:
            self.conn, addr = self.socket.accept()
            self.is_connected = True
            print(f"[NETWORK] Оппонент подключился: {addr}", flush=True)
            self._receive_loop()
        except Exception as e:
            print(f"[NETWORK] Ошибка при приеме соединения: {e}", flush=True)


    def _receive_loop(self):
        try:
            socket_file = self.conn.makefile('r', encoding='utf-8')
            for line in socket_file:
                line = line.strip()
                if not line: continue

                try:
                    packet_data = json.loads(line)
                    self.packet_queue.put(packet_data)
                except json.JSONDecodeError:
                    log_network.warning(f"Получен битый пакет: {line}")
        except Exception as e:
            log_network.error(f"Соединение разорвано: {e}")
        finally:
            self.close_connection()

    def send_data(self, data_dict):
        if not self.is_connected or not self.conn:
            return False

        try:
            json_str = json.dumps(data_dict) + "\n"
            with self._send_lock:
                self.conn.sendall(json_str.encode('utf-8'))
            return True
        except Exception as e:
            log_network.error(f"Ошибка отправки: {e}")
            self.close_connection()
            return False

    def close_connection(self):
        if not self.is_connected:
            return

        self.is_connected = False
        log_network.info("Закрытие соединения...")

        if self.conn:
            try:
                self.conn.close()
            except:
                pass
            self.conn = None

        if self.socket and self.is_server:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None