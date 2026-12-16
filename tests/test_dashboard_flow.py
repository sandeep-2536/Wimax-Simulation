import unittest

from config import SimulationConfig
from wimax_mac.flow_inspector import (
    build_comparison_payload,
    build_packet_flow_df,
    build_single_packet_payload,
    extract_packet_journeys,
    format_terminal_scenario_summary,
)
from wimax_mac.schedulers import (
    FIFOScheduler,
    PriorityScheduler,
    RoundRobinScheduler,
    WeightedPriorityScheduler,
)
from wimax_mac.simulation import generate_trace, run_simulation


class DashboardFlowTests(unittest.TestCase):
    def setUp(self):
        # Overload configuration guaranteed to produce Transmitted, Overflow drop, and Backlog packets
        self.config = SimulationConfig(
            num_subscribers=6,
            duration_s=1.5,
            link_rate_bps=4_000_000.0,
            queue_limit_packets_per_ss=25,
            seed=2026,
            traffic_intensity=1.5,
        )
        self.trace = generate_trace(self.config)
        self.factories = {
            "FIFO": FIFOScheduler,
            "Round Robin": RoundRobinScheduler,
            "Strict Priority": PriorityScheduler,
            "Weighted Priority": WeightedPriorityScheduler,
        }

    def test_journeys_and_flow_df_match_simulation_totals(self):
        for name, factory in self.factories.items():
            sched = factory(self.config.weighted_priorities) if name == "Weighted Priority" else factory()
            res, bs = run_simulation(self.config, sched, self.trace)
            df = build_packet_flow_df(bs)
            journeys = extract_packet_journeys(bs, self.config, self.trace)

            self.assertEqual(len(df), res["generated_packets"])
            self.assertEqual(len(journeys), res["generated_packets"])
            self.assertEqual((df["outcome"] == "Transmitted").sum(), res["delivered_packets"])
            self.assertEqual((df["outcome"] == "Overflow drop").sum(), res["dropped_packets"])
            self.assertEqual((df["outcome"] == "Backlog at end").sum(), res["queued_at_end"])

    def test_outcomes_and_payload_integrity(self):
        sched = PriorityScheduler()
        _, bs = run_simulation(self.config, sched, self.trace)
        journeys = extract_packet_journeys(bs, self.config, self.trace)

        tx_pkt = next(j for j in journeys.values() if j["outcome"] == "Transmitted")
        drop_pkt = next(j for j in journeys.values() if j["outcome"] == "Overflow drop")
        backlog_pkt = next(j for j in journeys.values() if j["outcome"] == "Backlog at end")

        # Transmitted payload
        tx_payload = build_single_packet_payload(tx_pkt, sched.name, "High")
        self.assertEqual(len(tx_payload["stages"]), 6)
        self.assertIsNotNone(tx_payload["frame"])
        self.assertIsNotNone(tx_payload["tx_end_s"])
        self.assertIsNotNone(tx_payload["delay_ms"])
        self.assertGreaterEqual(tx_payload["tx_end_s"], tx_payload["arrival_time_s"])
        self.assertEqual(
            [item["kind"] for item in tx_payload["timeline"]],
            ["conceptual", "measured", "measured", "measured", "measured"],
        )

        # Overflow drop payload must never fabricate TX fields
        drop_payload = build_single_packet_payload(drop_pkt, sched.name, "High")
        self.assertEqual(len(drop_payload["stages"]), 6)
        self.assertIsNone(drop_payload["frame"])
        self.assertIsNone(drop_payload["tx_end_s"])
        self.assertIsNone(drop_payload["delay_ms"])
        self.assertEqual(drop_payload["ss_queue_after_arrival"], self.config.queue_limit_packets_per_ss)
        self.assertIn("queue overflow", drop_payload["stages"][2]["summary"])

        # Backlog payload must never fabricate TX fields or drop status
        bl_payload = build_single_packet_payload(backlog_pkt, sched.name, "High")
        self.assertEqual(len(bl_payload["stages"]), 6)
        self.assertIsNone(bl_payload["frame"])
        self.assertIsNone(bl_payload["tx_end_s"])
        self.assertIsNone(bl_payload["delay_ms"])
        self.assertIsNotNone(bl_payload["backlog_position"])
        self.assertIn("BACKLOG", bl_payload["stages"][5]["summary"])

    def test_comparison_payload_uses_same_packet_id_across_all_schedulers(self):
        journeys_by_sched = {}
        for name, factory in self.factories.items():
            sched = factory(self.config.weighted_priorities) if name == "Weighted Priority" else factory()
            _, bs = run_simulation(self.config, sched, self.trace)
            journeys_by_sched[name] = extract_packet_journeys(bs, self.config, self.trace)

        target_pid = self.trace[len(self.trace) // 2].packet_id
        comp = build_comparison_payload(target_pid, journeys_by_sched, "High")
        self.assertEqual(comp["packet_id"], target_pid)
        self.assertEqual(len(comp["lanes"]), 4)
        self.assertEqual(
            [lane["scheduler"] for lane in comp["lanes"]],
            ["FIFO", "Round Robin", "Strict Priority", "Weighted Priority"],
        )

    def test_terminal_scenario_summary_formatting(self):
        import pandas as pd

        rows, class_rows = [], []
        replay_df = None
        for name, factory in self.factories.items():
            sched = factory(self.config.weighted_priorities) if name == "Weighted Priority" else factory()
            res, bs = run_simulation(self.config, sched, self.trace)
            s = {k: v for k, v in res.items() if not isinstance(v, (dict, list))}
            s.update(scenario="High load", traffic_intensity=self.config.traffic_intensity)
            rows.append(s)
            for tc in res["per_traffic_class"]:
                class_rows.append({**tc, "scenario": "High load", "algorithm": name})
            if name == "Weighted Priority":
                replay_df = build_packet_flow_df(bs)

        text = format_terminal_scenario_summary(
            "High load", pd.DataFrame(rows), pd.DataFrame(class_rows), replay_df
        )
        self.assertIn("High load: subscribers=6, intensity=1.50", text)
        self.assertIn("Scheduler comparison:", text)
        self.assertIn("Payload bytes (generated trace is shared; sent bytes vary by scheduler):", text)
        self.assertIn("Packet-transfer replay: High load / Weighted Priority", text)
        self.assertIn("FIFO", text)
        self.assertIn("Weighted Priority", text)


if __name__ == "__main__":
    unittest.main()
