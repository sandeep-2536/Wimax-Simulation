import unittest
from config import SimulationConfig
from wimax_mac.schedulers import FCFSScheduler, RoundRobinScheduler, PriorityScheduler, WeightedPriorityScheduler
from wimax_mac.simulation import run_simulation, generate_trace
from wimax_mac.packet import Packet
from wimax_mac.metrics import jain_fairness

class SimulationTests(unittest.TestCase):
    def test_frame_capacity_is_correct(self):
        cfg = SimulationConfig()
        self.assertEqual(cfg.frame_capacity_bits, 50_000)

    def test_fairness_bounds(self):
        self.assertAlmostEqual(jain_fairness([10, 10, 10]), 1.0)
        self.assertGreaterEqual(jain_fairness([1, 10, 100]), 0.0)
        self.assertLessEqual(jain_fairness([1, 10, 100]), 1.0)

    def test_all_schedulers_run(self):
        cfg = SimulationConfig(num_subscribers=3, duration_s=0.5, seed=123)
        for scheduler in (FCFSScheduler(), RoundRobinScheduler(), PriorityScheduler(), WeightedPriorityScheduler()):
            result, _ = run_simulation(cfg, scheduler)
            self.assertGreater(result["generated_packets"], 0)
            self.assertGreaterEqual(result["delivered_packets"], 0)
            self.assertLessEqual(
                result["delivered_packets"] + result["queued_at_end"],
                result["generated_packets"]
            )

    def test_trace_is_reproducible_and_shared(self):
        cfg = SimulationConfig(num_subscribers=2, duration_s=.2, seed=44)
        trace = generate_trace(cfg)
        self.assertEqual(trace, generate_trace(cfg))
        a, _ = run_simulation(cfg, FCFSScheduler(), trace)
        b, _ = run_simulation(cfg, RoundRobinScheduler(), trace)
        self.assertEqual(a['generated_packets'], b['generated_packets'])

    def test_transmissions_follow_arrival_and_frame_boundaries(self):
        cfg = SimulationConfig(num_subscribers=2, duration_s=.1, seed=5)
        _, bs = run_simulation(cfg, RoundRobinScheduler())
        for event in bs.transmission_log:
            packet = next(p for p in generate_trace(cfg) if p.packet_id == event['packet_id'])
            self.assertGreaterEqual(event['time_s'], packet.arrival_time_s)
            self.assertLessEqual(event['tx_end_s'], (event['frame'] + 1) * cfg.frame_duration_s + 1e-12)

    def test_queue_overflow_is_distinct_from_backlog(self):
        cfg = SimulationConfig(num_subscribers=5, duration_s=1, link_rate_bps=100_000,
                               queue_limit_packets_per_ss=2, seed=8)
        result, bs = run_simulation(cfg, PriorityScheduler())
        self.assertGreater(result['dropped_packets'], 0)
        self.assertGreater(result['queued_at_end'], 0)
        self.assertEqual(result['dropped_packets'], len(bs.drop_log))

    def test_packet_frame_capacity_baseline(self):
        cfg=SimulationConfig()
        self.assertEqual(cfg.frame_capacity_bits, 50_000)

    def test_byte_accounting_matches_delivered_throughput(self):
        cfg=SimulationConfig(num_subscribers=2,duration_s=.2,seed=17)
        result,_=run_simulation(cfg,RoundRobinScheduler())
        self.assertAlmostEqual(result['delivered_bytes']*8,result['throughput_mbps']*cfg.duration_s*1_000_000)
        classes=result['per_traffic_class']
        self.assertEqual(sum(x['transmitted_bytes'] for x in classes),result['delivered_bytes'])
        self.assertTrue(all(x['generated_bytes']>=x['transmitted_bytes'] for x in classes))

if __name__ == "__main__":
    unittest.main()
