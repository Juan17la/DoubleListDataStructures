import time
from datetime import datetime


class ClientRequest:
    def __init__(self, client_id: str, timestamp: float = None):
        self.client_id: str = client_id
        self.timestamp: float = timestamp if timestamp is not None else time.time()
        self.prev: "ClientRequest | None" = None
        self.next: "ClientRequest | None" = None

    def formatted_time(self) -> str:
        return datetime.fromtimestamp(self.timestamp).strftime("%H:%M:%S")

    def __str__(self) -> str:
        return f"[{self.client_id} @ {self.formatted_time()}]"
