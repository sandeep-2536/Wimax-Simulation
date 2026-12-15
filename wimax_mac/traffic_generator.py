"""Poisson packet-arrival generator with reproducible random seeds."""
import numpy as np
from .packet import Packet

class TrafficGenerator:
    def __init__(self, config, seed: int):
        self.config = config
        self.rng = np.random.default_rng(seed)
        self.next_packet_id = 0
        t = config.traffic
        self.classes = {
            "voice": (t.voice_pps * config.traffic_intensity, t.voice_size_bytes),
            "video": (t.video_pps * config.traffic_intensity, t.video_size_bytes),
            "data": (t.data_pps * config.traffic_intensity, t.data_size_bytes),
        }

    def generate_frame(self, frame_start_s: float, frame_duration_s: float, num_subscribers: int):
        """Generate arrivals in this frame; return packets ordered by arrival time."""
        arrivals = []
        for sid in range(num_subscribers):
            for traffic_type, (rate, size) in self.classes.items():
                count = self.rng.poisson(rate * frame_duration_s)
                if count:
                    offsets = self.rng.uniform(0.0, frame_duration_s, size=count)
                    for offset in offsets:
                        packet = Packet(
                            packet_id=self.next_packet_id,
                            subscriber_id=sid,
                            traffic_type=traffic_type,
                            size_bytes=size,
                            arrival_time_s=frame_start_s + float(offset),
                            priority=self.config.traffic.priorities[traffic_type],
                            queue_entry_time_s=frame_start_s + float(offset),
                        )
                        self.next_packet_id += 1
                        arrivals.append(packet)
        arrivals.sort(key=lambda p: (p.arrival_time_s, p.packet_id))
        return arrivals
