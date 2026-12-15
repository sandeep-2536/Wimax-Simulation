"""Base station: subscriber registry, finite queues and packet accounting."""
from .subscriber import SubscriberStation

class BaseStation:
    def __init__(self, num_subscribers: int, traffic_types, queue_limit_packets: int):
        self.subscribers = {
            sid: SubscriberStation(sid, traffic_types)
            for sid in range(num_subscribers)
        }
        self.queue_limit_packets = queue_limit_packets
        self.generated = 0
        self.dropped = 0
        self.delivered = 0
        self.delivered_bits = 0
        self.delay_samples = []

    def add_packet(self, packet):
        self.generated += 1
        ss = self.subscribers[packet.subscriber_id]
        ss.generated += 1
        accepted = ss.enqueue(packet, self.queue_limit_packets)
        if not accepted:
            self.dropped += 1
        return accepted

    def has_backlog(self) -> bool:
        return any(ss.queued_packets() for ss in self.subscribers.values())

    def deliver(self, packet, delivery_time_s: float):
        delay = max(0.0, delivery_time_s - packet.arrival_time_s)
        ss = self.subscribers[packet.subscriber_id]
        ss.delivered += 1
        ss.delivered_bits += packet.size_bits
        self.delivered += 1
        self.delivered_bits += packet.size_bits
        self.delay_samples.append(delay)
        return delay

    def queued_packets(self) -> int:
        return sum(ss.queued_packets() for ss in self.subscribers.values())
