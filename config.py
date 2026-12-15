"""Central configuration for the WiMAX-style MAC simulation.

All values are configurable assumptions for a MAC-level model. They are not
claimed to be mandatory IEEE 802.16 PHY/MAC parameter values.
"""
from dataclasses import dataclass, field
from typing import Dict

@dataclass
class TrafficConfig:
    # Mean packet inter-arrival rates per subscriber (packets/second).
    # The Poisson process is a convenient traffic model, not a trace of a
    # particular commercial network.
    voice_pps: float = 35.0
    video_pps: float = 80.0
    data_pps: float = 18.0
    # Fixed packet sizes in bytes for this baseline workload.
    voice_size_bytes: int = 160
    video_size_bytes: int = 1200
    data_size_bytes: int = 1500
    # Relative scheduler priority: larger number means higher priority.
    priorities: Dict[str, int] = field(default_factory=lambda: {
        "voice": 3, "video": 2, "data": 1
    })

@dataclass
class SimulationConfig:
    num_subscribers: int = 10
    duration_s: float = 60.0
    frame_duration_s: float = 0.005       # 5 ms scheduling frame
    link_rate_bps: float = 10_000_000.0   # 10 Mbps shared downlink
    queue_limit_packets_per_ss: int = 210 # total packets per subscriber, shared across traffic classes
    seed: int = 7
    traffic_intensity: float = 1.0
    delay_threshold_ms: float = 100.0
    weighted_priorities: Dict[str, int] = field(default_factory=lambda: {
        "voice": 5, "video": 3, "data": 1
    })
    traffic: TrafficConfig = field(default_factory=TrafficConfig)

    @property
    def frame_capacity_bits(self) -> int:
        return int(self.link_rate_bps * self.frame_duration_s)

    @property
    def number_of_frames(self) -> int:
        return int(self.duration_s / self.frame_duration_s)

    @property
    def expected_offered_mbps_per_subscriber(self) -> float:
        t = self.traffic
        return self.traffic_intensity * sum((rate * size * 8)
            for rate, size in ((t.voice_pps, t.voice_size_bytes),
                               (t.video_pps, t.video_size_bytes),
                               (t.data_pps, t.data_size_bytes))) / 1e6
