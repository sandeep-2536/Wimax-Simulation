"""Subscriber Station (SS) queue model."""
from collections import deque
from typing import Dict, Deque, Optional
from .packet import Packet

class SubscriberStation:
    def __init__(self, subscriber_id: int, traffic_types):
        self.subscriber_id = subscriber_id
        self.queues: Dict[str, Deque[Packet]] = {
            traffic: deque() for traffic in traffic_types
        }
        self.generated = 0
        self.delivered = 0
        self.dropped = 0
        self.delivered_bits = 0

    def queued_packets(self) -> int:
        return sum(len(q) for q in self.queues.values())

    def enqueue(self, packet: Packet, limit_packets: int) -> bool:
        """Enqueue unless the subscriber's aggregate buffer is full."""
        if self.queued_packets() >= limit_packets:
            self.dropped += 1
            return False
        self.queues[packet.traffic_type].append(packet)
        return True

    def head_packet(self, traffic_type: str) -> Optional[Packet]:
        q = self.queues[traffic_type]
        return q[0] if q else None

    def pop_packet(self, traffic_type: str) -> Packet:
        return self.queues[traffic_type].popleft()

    def push_front(self, packet: Packet):
        """Restore a selected packet to the front if it cannot transmit this frame."""
        self.queues[packet.traffic_type].appendleft(packet)

    def oldest_head(self):
        """Return (traffic_type, packet) for oldest head across class queues."""
        candidates = [(t, q[0]) for t, q in self.queues.items() if q]
        if not candidates:
            return None
        return min(candidates, key=lambda item: (item[1].arrival_time_s, item[1].packet_id))
