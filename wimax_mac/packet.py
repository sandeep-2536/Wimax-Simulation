"""Packet data structure used by traffic generators, queues and schedulers."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Packet:
    packet_id: int
    subscriber_id: int
    traffic_type: str
    size_bytes: int
    arrival_time_s: float
    priority: int
    queue_entry_time_s: float = 0.0

    @property
    def size_bits(self) -> int:
        return self.size_bytes * 8
