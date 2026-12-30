# udp_link.py: komunikacja UDP między dekoderem a interfejsem na jednym komputerze.
import json
import socket

class UdpSender:
    def __init__(self, host, port):
        self.adres = (host, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(self, wiadomosc):
        try:
            self.sock.sendto(json.dumps(wiadomosc).encode("utf-8"), self.adres)
        except OSError:
            pass                                                # brak odbiorcy nie zatrzymuje pętli bodźców

class UdpReceiver:
    def __init__(self, port, host="127.0.0.1"):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.setblocking(False)                            # poll() nie czeka

    def poll(self):
        """Zwraca listę wiadomości, które przyszły od ostatniego wywołania (może być pusta)."""
        wiadomosci = []
        while True:
            try:
                dane, _ = self.sock.recvfrom(65536)
            except BlockingIOError:
                break
            try:
                wiadomosci.append(json.loads(dane.decode("utf-8")))
            except ValueError:
                pass
        return wiadomosci

    def close(self):
        self.sock.close()
