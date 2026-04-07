from .client_request import ClientRequest


class AccessLog:
    def __init__(self):
        self.head: ClientRequest | None = None
        self.tail: ClientRequest | None = None
        self.length: int = 0

    def add_to_end(self, client_id: str, timestamp: float = None) -> ClientRequest:
        new_request = ClientRequest(client_id, timestamp)
        if self.tail is None:
            self.head = self.tail = new_request
        else:
            new_request.prev = self.tail
            self.tail.next = new_request
            self.tail = new_request
        self.length += 1
        return new_request

    def add_to_start(self, client_id: str, timestamp: float = None) -> ClientRequest:
        new_request = ClientRequest(client_id, timestamp)
        if self.head is None:
            self.head = self.tail = new_request
        else:
            new_request.next = self.head
            self.head.prev = new_request
            self.head = new_request
        self.length += 1
        return new_request

    def traverse_to_index(self, index: int) -> ClientRequest:
        if index < 0 or index >= self.length:
            raise IndexError(f"Index {index} out of range (length={self.length})")

        if index <= self.length // 2:
            current = self.head
            for _ in range(index):
                current = current.next
        else:
            current = self.tail
            for _ in range(self.length - 1 - index):
                current = current.prev
        return current

    def insert(self, index: int, client_id: str, timestamp: float = None) -> ClientRequest:
        if index <= 0:
            return self.add_to_start(client_id, timestamp)
        if index >= self.length:
            return self.add_to_end(client_id, timestamp)

        new_request = ClientRequest(client_id, timestamp)
        before = self.traverse_to_index(index - 1)
        after = before.next

        new_request.prev = before
        new_request.next = after
        before.next = new_request
        if after is not None:
            after.prev = new_request

        self.length += 1
        return new_request

    def remove(self, index: int) -> ClientRequest:
        if self.length == 0:
            raise IndexError("Cannot remove from an empty log")
        if index < 0 or index >= self.length:
            raise IndexError(f"Index {index} out of range (length={self.length})")

        target = self.traverse_to_index(index)

        if target.prev is not None:
            target.prev.next = target.next
        else:
            self.head = target.next

        if target.next is not None:
            target.next.prev = target.prev
        else:
            self.tail = target.prev

        target.prev = None
        target.next = None
        self.length -= 1
        return target

    def print_list(self) -> str:
        if self.head is None:
            return "(vacío)"
        parts = []
        current = self.head
        idx = 0
        while current is not None:
            parts.append(f"  [{idx}] {current}")
            current = current.next
            idx += 1
        return "\n".join(parts)

    def remove_head(self) -> ClientRequest:
        return self.remove(0)

    def __len__(self) -> int:
        return self.length
