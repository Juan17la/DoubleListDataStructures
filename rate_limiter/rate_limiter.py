import time

from .access_log import AccessLog


class RateLimiter:
    def __init__(self, max_requests: int = 5, window_seconds: int = 10):
        self.max_requests: int = max_requests
        self.window_seconds: int = window_seconds
        self.log: AccessLog = AccessLog()

    def _purge_expired(self) -> int:
        cutoff = time.time() - self.window_seconds
        removed = 0
        while self.log.head is not None and self.log.head.timestamp < cutoff:
            self.log.remove_head()
            removed += 1
        return removed

    def allow_request(self, client_id: str) -> tuple[bool, str]:
        self._purge_expired()

        count = 0
        current = self.log.head
        while current is not None:
            if current.client_id == client_id:
                count += 1
            current = current.next

        if count >= self.max_requests:
            return False, (
                f"RECHAZADA — {client_id} superó el límite "
                f"({self.max_requests} peticiones / {self.window_seconds}s)"
            )

        self.log.add_to_end(client_id)
        return True, (
            f"ACEPTADA  — {client_id} "
            f"({count + 1}/{self.max_requests} en ventana)"
        )

    def force_add_to_start(self, client_id: str) -> str:
        self._purge_expired()
        req = self.log.add_to_start(client_id)
        return f"Petición insertada al inicio: {req}"

    def force_insert_at(self, index: int, client_id: str) -> str:
        self._purge_expired()
        req = self.log.insert(index, client_id)
        return f"Petición insertada en índice {index}: {req}"

    def remove_at(self, index: int) -> str:
        removed = self.log.remove(index)
        return f"Petición eliminada en índice {index}: {removed}"

    def update_config(self, max_requests: int, window_seconds: int) -> None:
        """Updates rate-limiting parameters without discarding the existing queue."""
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._purge_expired()

    def simulate_burst(self, client_id: str, count: int) -> list[tuple[bool, str]]:
        """Sends `count` requests from client_id in sequence. Returns one result per request."""
        return [self.allow_request(client_id) for _ in range(count)]

    def get_status(self) -> str:
        self._purge_expired()
        count = len(self.log)
        header = (
            f"Estado del Rate Limiter\n"
            f"{'─' * 40}\n"
            f"Límite    : {self.max_requests} peticiones\n"
            f"Ventana   : {self.window_seconds} segundos\n"
            f"En cola   : {count} petición(es)\n"
            f"{'─' * 40}\n"
        )
        return header + self.log.print_list()
