import socket
import logging

from .protocol import *

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                    encoding="utf-8")

class TcpServer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.address = ("127.0.0.1",4241)
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client_socket = None
        self.client_addr = None
        self.flag = 0
        self.size = 0

    def creat(self):
        self.logger.info("Created the socket")
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.logger.info("Bound the IP: 127.0.0.1:4241")
        self.socket.bind(self.address)
        self.socket.settimeout(1)

    def listening(self):
        if self.client_addr == None or self.client_socket == None:
            try:
                self.logger.info("Waiting for client...")
                self.socket.listen(128)
                self.client_socket, self.client_addr = self.socket.accept()
                self.client_socket.settimeout(5)
                self.logger.info("Successfully connected")
            except socket.timeout: return
        else: return

    def close(self):
        if self.client_addr == None or self.client_socket == None:
            return
        else:
            self.logger.info("Connection was closed")
            self.client_socket.close()
            self.client_addr, self.client_socket = None, None

    def connecting(self):
        if self.client_addr == None or self.client_socket == None:
            return
        try:

            self.logger.info("Waiting for task...")

            data = self.client_socket.recv(1024)
            if data:
                for line in data.split(b"\r\n"):
                    if not line: continue
                    line, self.flag, self.size = Parser.protocol_judge(line)
                    self.client_socket.sendall(line)

                if self.flag == 1:
                    self.logger.info("Start getting point set")
                    src = bytearray()
                    while len(src) < self.size:
                        chunk = self.client_socket.recv(self.size-len(src))
                        if not chunk:
                            raise ConnectionAbortedError
                        else:
                            src += chunk
                            
                    parser = Parser(src)
                    while self.flag != 2:
                        ret = parser.protocol_parsing()
                        if ret == None:
                            raise ConnectionAbortedError
                        
                        line, self.flag = ret
                        self.client_socket.sendall(line)

                    self.flag = 0
            else:
                self.close()

        except socket.timeout:
            return
        except ConnectionAbortedError as e:
            self.logger.warning("Connection was aborted: %s",e)
            self.close()
        except ConnectionResetError as e:
            self.logger.warning("Connection reset: %s", e)
            self.close()
        except OSError as e:
            self.logger.error("Socket error: %s", e)
            self.close()


class TcpClient:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.address = ("127.0.0.1",4241)
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.is_connected = False

    def connecting(self):
        if self.is_connected == False:
            self.logger.info("Waiting for connection: 127.0.0.1:4241")
            try:
                # self.socket.connect(self.address)
                # socket.create_connection()省去了 self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket = socket.create_connection(self.address, timeout=5)
                self.socket.settimeout(2)
                self.is_connected = True
                self.logger.info("Connected successfully")
            except (socket.timeout, ConnectionError, OSError) as e:
                self.logger.error("Connection failed: timeout=5s")
        else:
            self.socket.sendall(b"hello\r\n")
            try:
                data = self.socket.recv(1024)
                if data:
                    for line in data.split(b"\r\n"):
                        if line:
                            self.logger.info("%r", line)
            except socket.timeout: return
            
