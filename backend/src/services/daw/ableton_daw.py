import socket
import json
from .daw_interface import DAWInterface


class AbletonDAW(DAWInterface):
    DEFAULT_HOST = "localhost"
    DEFAULT_PORT = 9877

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
        self.host = host
        self.port = port

    def list_instruments(self) -> list[dict]:
        response = self._send_command({"type": "list_instruments", "params": {}})
        if response.get("status") != "success":
            raise RuntimeError(f"Failed to list instruments: {response.get('message', 'Unknown error')}")
        return response.get("result", {}).get("instruments", [])

    def _send_command(self, command: dict) -> dict:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(10.0)
        try:
            client.connect((self.host, self.port))
            client.sendall(json.dumps(command).encode("utf-8"))

            buffer = b""
            while True:
                data = client.recv(8192)
                if not data:
                    break
                buffer += data
                try:
                    return json.loads(buffer.decode("utf-8"))
                except json.JSONDecodeError:
                    continue

            raise RuntimeError("No response received from Ableton")
        except socket.timeout:
            raise RuntimeError("Connection timed out — is Ableton running with the remote script loaded?")
        except ConnectionRefusedError:
            raise RuntimeError(f"Could not connect to Ableton on {self.host}:{self.port}")
        finally:
            client.close()
