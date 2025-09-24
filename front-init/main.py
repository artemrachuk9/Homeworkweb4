import socket
import threading
import os
import json
from datetime import datetime
from urllib.parse import unquote_plus

HOST = 'localhost'
HTTP_PORT = 3000
UDP_PORT = 5000
DATA_PATH = os.path.join('storage', 'data.json')


def handle_client(conn):
    try:
        request = conn.recv(2048).decode()
        if not request:
            conn.close()
            return

        lines = request.split('\r\n')
        method, path, *_ = lines[0].split()

        if method == 'POST' and path == '/message':
            body = request.split('\r\n\r\n', 1)[1]
            params = {}
            for pair in body.split('&'):
                if '=' in pair:
                    key, value = pair.split('=')
                    params[key] = unquote_plus(value)

            username = params.get('username', '')
            message = params.get('message', '')

            payload = json.dumps({
                "username": username,
                "message": message
            }).encode('utf-8')

           
            udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp_sock.sendto(payload, (HOST, UDP_PORT))

            response = b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\nMessage sent!'
            conn.send(response)
            conn.close()
            return

        if path == '/':
            path = '/index.html'

        file_path = '.' + path
        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                content = f.read()
            conn.send(b'HTTP/1.1 200 OK\r\n\r\n' + content)
        else:
            try:
                error_path = os.path.join(os.path.dirname(__file__), 'error.html')
                with open(error_path, 'rb') as f:
                    error_page = f.read()
                conn.send(b'HTTP/1.1 404 Not Found\r\n\r\n' + error_page)
            except Exception as e:
                conn.send(b'HTTP/1.1 404 Not Found\r\n\r\n404 Not Found')
                print(f"❌ Не вдалося завантажити error.html: {e}")
    except Exception as e:
        print(f"❌ HTTP помилка: {e}")
    finally:
        conn.close()

def http_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, HTTP_PORT))
    server.listen(5)
    print(f"🌐 HTTP сервер запущено на порту {HTTP_PORT}")
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn,), daemon=True).start()


def udp_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, UDP_PORT))
    print(f"📡 UDP сервер запущено на порту {UDP_PORT}")

    while True:
        data, addr = sock.recvfrom(1024)
        try:
            decoded = data.decode('utf-8')
            message_dict = json.loads(decoded)
            timestamp = str(datetime.now())

            if os.path.exists(DATA_PATH):
                with open(DATA_PATH, 'r', encoding='utf-8') as f:
                    all_data = json.load(f)
            else:
                all_data = {}

            all_data[timestamp] = message_dict

            with open(DATA_PATH, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=2)

            print(f"✅ Збережено: {message_dict}")
        except Exception as e:
            print(f"❌ UDP помилка: {e}")


if __name__ == '__main__':
    threading.Thread(target=http_server, daemon=True).start()
    threading.Thread(target=udp_server, daemon=True).start()
    print("🟢 Обидва сервери працюють")

    while True:
        pass