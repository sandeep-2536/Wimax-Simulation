"""Extract exact packet-level journeys, queue snapshots, explanations, and timelines
from existing WiMAX MAC simulation logs without modifying simulation behavior.
"""
from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


SCHEDULER_ACCENTS = {
    "FCFS": "#38bdf8",
    "Round Robin": "#f59e0b",
    "Strict Priority": "#10b981",
    "Weighted Priority": "#a855f7",
}

TRAFFIC_META = {
    "voice": {"label": "Voice", "color": "#f43f5e", "bg": "rgba(244, 63, 94, 0.16)"},
    "video": {"label": "Video", "color": "#3b82f6", "bg": "rgba(59, 130, 246, 0.16)"},
    "data": {"label": "Data", "color": "#10b981", "bg": "rgba(16, 185, 129, 0.16)"},
}


def build_packet_flow_df(bs) -> pd.DataFrame:
    """Join every generated packet to its transmit, drop, or backlog result."""
    tx_by_id = {event["packet_id"]: event for event in bs.transmission_log}
    drop_by_id = {event["packet_id"]: event for event in bs.drop_log}
    backlog_ids = {
        packet.packet_id
        for station in bs.subscribers.values()
        for queue in station.queues.values()
        for packet in queue
    }
    rows = []
    for arrival in bs.arrival_log:
        packet_id = arrival["packet_id"]
        tx, drop = tx_by_id.get(packet_id), drop_by_id.get(packet_id)
        if tx:
            outcome = "Transmitted"
        elif drop:
            outcome = "Overflow drop"
        else:
            outcome = "Backlog at end" if packet_id in backlog_ids else "Not admitted"
        rows.append(
            {
                "packet_id": packet_id,
                "subscriber_id": arrival["subscriber_id"],
                "traffic_type": arrival["traffic_type"],
                "size_bytes": arrival["size_bytes"],
                "arrival_time_s": arrival["time_s"],
                "subscriber_queue_after_arrival": arrival["subscriber_queue_after"],
                "network_queue_after_arrival": arrival["queue_length_after"],
                "outcome": outcome,
                "transmit_time_s": tx["time_s"] if tx else None,
                "tx_end_s": tx["tx_end_s"] if tx else None,
                "frame": tx["frame"] if tx else None,
                "delay_ms": tx["delay_ms"] if tx else None,
                "tx_queue_before": tx["queue_before"] if tx else None,
                "tx_queue_after": tx["queue_after"] if tx else None,
                "scheduler_decision": tx["decision"] if tx else None,
                "drop_reason": drop["reason"] if drop else None,
            }
        )
    return pd.DataFrame(rows)


def extract_packet_journeys(bs, config, trace) -> Dict[int, Dict[str, Any]]:
    """Reconstruct exact queue states and event details for every packet in a run.

    Uses only the recorded arrival_log, transmission_log, drop_log, final subscriber
    queues, trace priorities, and SimulationConfig values.
    """
    num_ss = len(bs.subscribers)
    kinds = ("voice", "video", "data")
    priorities_by_id = {p.packet_id: int(p.priority) for p in trace}
    tx_by_id = {event["packet_id"]: event for event in bs.transmission_log}
    drop_by_id = {event["packet_id"]: event for event in bs.drop_log}

    backlog_positions: Dict[int, int] = {}
    end_ss_class_queues: Dict[int, Dict[str, int]] = {}
    end_waiting_by_class = {k: 0 for k in kinds}
    for sid, station in bs.subscribers.items():
        end_ss_class_queues[sid] = {k: len(station.queues[k]) for k in kinds}
        for k in kinds:
            end_waiting_by_class[k] += len(station.queues[k])
            for pos, pkt in enumerate(station.queues[k]):
                backlog_positions[pkt.packet_id] = pos + 1

    # Replay arrival_log and transmission_log chronologically to capture exact per-class
    # queue snapshots at admission and at scheduler selection without altering the engine.
    ss_queues = {sid: {k: 0 for k in kinds} for sid in range(num_ss)}
    arrival_snapshots: Dict[int, Dict[str, Any]] = {}
    tx_snapshots: Dict[int, Dict[str, Any]] = {}

    arrivals = bs.arrival_log
    txs = bs.transmission_log
    arr_idx = 0

    def process_arrival(arr: Dict[str, Any]) -> None:
        sid = int(arr["subscriber_id"])
        kind = str(arr["traffic_type"])
        before_class = dict(ss_queues[sid])
        before_total = sum(before_class.values())
        if arr["admitted"]:
            ss_queues[sid][kind] += 1
        after_class = dict(ss_queues[sid])
        after_total = sum(after_class.values())
        arrival_snapshots[int(arr["packet_id"])] = {
            "ss_queue_before": before_total,
            "ss_queue_after": after_total,
            "ss_class_before": before_class,
            "ss_class_after": after_class,
            "network_queue_after": int(arr["queue_length_after"]),
        }

    for tx in txs:
        tx_start = float(tx["time_s"])
        while arr_idx < len(arrivals) and float(arrivals[arr_idx]["time_s"]) <= tx_start + 1e-15:
            process_arrival(arrivals[arr_idx])
            arr_idx += 1

        sid = int(tx["subscriber_id"])
        kind = str(tx["traffic_type"])
        pid = int(tx["packet_id"])
        ss_class_before_tx = dict(ss_queues[sid])
        waiting_by_class = {
            k: sum(ss_queues[s][k] for s in range(num_ss)) for k in kinds
        }
        active_ss_count = sum(1 for s in range(num_ss) if sum(ss_queues[s].values()) > 0)
        total_waiting_before_tx = sum(waiting_by_class.values())

        if ss_queues[sid][kind] > 0:
            ss_queues[sid][kind] -= 1
        ss_class_after_tx = dict(ss_queues[sid])

        size_bits = int(tx["size_bytes"]) * 8
        remaining_after = int(tx["remaining_frame_bits"])
        frame_capacity = int(config.frame_capacity_bits)
        used_after = max(0, frame_capacity - remaining_after)
        used_before = max(0, used_after - size_bits)

        tx_snapshots[pid] = {
            "ss_class_before_tx": ss_class_before_tx,
            "ss_class_after_tx": ss_class_after_tx,
            "waiting_by_class": waiting_by_class,
            "total_waiting_before_tx": total_waiting_before_tx,
            "active_ss_count": active_ss_count,
            "frame_used_bits_before": used_before,
            "frame_used_bits_after": used_after,
            "remaining_frame_bits": remaining_after,
            "frame_capacity_bits": frame_capacity,
        }

    while arr_idx < len(arrivals):
        process_arrival(arrivals[arr_idx])
        arr_idx += 1

    journeys: Dict[int, Dict[str, Any]] = {}
    for arr in arrivals:
        pid = int(arr["packet_id"])
        sid = int(arr["subscriber_id"])
        kind = str(arr["traffic_type"])
        size_bytes = int(arr["size_bytes"])
        size_bits = size_bytes * 8
        arr_snap = arrival_snapshots[pid]
        tx = tx_by_id.get(pid)
        drop = drop_by_id.get(pid)
        priority = priorities_by_id.get(pid, int(config.traffic.priorities.get(kind, 1)))

        if tx:
            outcome = "Transmitted"
            tx_snap = tx_snapshots[pid]
            tx_start_s = float(tx["time_s"])
            tx_end_s = float(tx["tx_end_s"])
            delay_ms = float(tx["delay_ms"])
            frame = int(tx["frame"])
            decision = str(tx["decision"])
            tx_queue_before = int(tx["queue_before"])
            tx_queue_after = int(tx["queue_after"])
        elif drop:
            outcome = "Overflow drop"
            tx_snap = None
            tx_start_s = None
            tx_end_s = None
            delay_ms = None
            frame = None
            decision = None
            tx_queue_before = None
            tx_queue_after = None
        else:
            outcome = "Backlog at end" if pid in backlog_positions else "Not admitted"
            tx_snap = None
            tx_start_s = None
            tx_end_s = None
            delay_ms = None
            frame = None
            decision = None
            tx_queue_before = None
            tx_queue_after = None

        journeys[pid] = {
            "packet_id": pid,
            "subscriber_id": sid,
            "subscriber_label": f"SS-{sid:02d}",
            "traffic_type": kind,
            "traffic_label": TRAFFIC_META[kind]["label"],
            "size_bytes": size_bytes,
            "size_bits": size_bits,
            "priority": priority,
            "arrival_time_s": float(arr["time_s"]),
            "admitted": bool(arr["admitted"]),
            "queue_limit": int(config.queue_limit_packets_per_ss),
            "duration_s": float(config.duration_s),
            "frame_capacity_bits": int(config.frame_capacity_bits),
            "link_rate_mbps": float(config.link_rate_bps) / 1e6,
            "ss_queue_before_arrival": arr_snap["ss_queue_before"],
            "ss_queue_after_arrival": arr_snap["ss_queue_after"],
            "ss_class_before_arrival": arr_snap["ss_class_before"],
            "ss_class_after_arrival": arr_snap["ss_class_after"],
            "network_queue_after_arrival": arr_snap["network_queue_after"],
            "outcome": outcome,
            "frame": frame,
            "tx_start_s": tx_start_s,
            "tx_end_s": tx_end_s,
            "tx_duration_ms": ((tx_end_s - tx_start_s) * 1000.0) if tx_end_s is not None else None,
            "delay_ms": delay_ms,
            "scheduler_decision": decision,
            "tx_queue_before": tx_queue_before,
            "tx_queue_after": tx_queue_after,
            "tx_snapshot": tx_snap,
            "drop_reason": str(drop["reason"]) if drop else None,
            "backlog_position": backlog_positions.get(pid),
            "end_ss_class_queues": end_ss_class_queues[sid] if outcome == "Backlog at end" else None,
            "end_ss_total": sum(end_ss_class_queues[sid].values()) if outcome == "Backlog at end" else None,
            "end_waiting_by_class": end_waiting_by_class if outcome == "Backlog at end" else None,
        }

    return journeys


def _waiting_summary_text(waiting_by_class: Dict[str, int] | None) -> str:
    if not waiting_by_class:
        return "Voice: 0, Video: 0, Data: 0"
    return (
        f"Voice: {waiting_by_class['voice']}, "
        f"Video: {waiting_by_class['video']}, "
        f"Data: {waiting_by_class['data']}"
    )


def build_stage_content(journey: Dict[str, Any], scheduler_name: str) -> Dict[str, Any]:
    """Build stage-by-stage dynamic explanations and measured event timeline."""
    pid = journey["packet_id"]
    ss = journey["subscriber_label"]
    kind_label = journey["traffic_label"]
    kind = journey["traffic_type"]
    size_b = journey["size_bytes"]
    size_bits = journey["size_bits"]
    prio = journey["priority"]
    arr_t = journey["arrival_time_s"]
    limit = journey["queue_limit"]
    q_before = journey["ss_queue_before_arrival"]
    q_after = journey["ss_queue_after_arrival"]
    c_before = journey["ss_class_before_arrival"][kind]
    c_after = journey["ss_class_after_arrival"][kind]
    outcome = journey["outcome"]

    stages: List[Dict[str, str]] = [
        {
            "stage": 1,
            "name": "Packet Generation",
            "node": "SUBSCRIBER STATION -> TRAFFIC GENERATOR",
            "summary": (
                f"Seeded Poisson generator at {ss} creates {kind_label} packet #{pid:,} "
                f"({size_b:,} bytes / {size_bits:,} bits, priority {prio})."
            ),
            "detail": (
                f"All four schedulers receive this identical generated packet from the shared trace "
                f"so scheduling decisions can be compared fairly."
            ),
        },
        {
            "stage": 2,
            "name": "Packet Arrival",
            "node": "PACKET ARRIVAL",
            "summary": (
                f"Packet #{pid:,} ({kind_label}, {size_b:,} B) arrives at {ss}'s MAC input "
                f"at t = {arr_t:.4f} s."
            ),
            "detail": (
                f"Destination subscriber {ss} currently holds {q_before}/{limit} packets across its "
                f"shared Voice, Video, and Data buffer prior to admission check."
            ),
        },
    ]

    # Stage 3: Queue Admission
    if outcome == "Overflow drop":
        stages.append(
            {
                "stage": 3,
                "name": "Queue Admission",
                "node": "SUBSCRIBER QUEUE (REJECTED)",
                "summary": (
                    f"Admission rejected at {ss}: shared queue occupancy was {q_before}/{limit} packets "
                    f"(0 free slots). Packet #{pid:,} dropped due to {journey['drop_reason']}."
                ),
                "detail": (
                    f"Before and after occupancy remain {q_before} -> {q_after}/{limit} packets "
                    f"(Voice: {journey['ss_class_after_arrival']['voice']}, "
                    f"Video: {journey['ss_class_after_arrival']['video']}, "
                    f"Data: {journey['ss_class_after_arrival']['data']})."
                ),
            }
        )
    else:
        stages.append(
            {
                "stage": 3,
                "name": "Queue Admission",
                "node": "SUBSCRIBER QUEUE (ADMITTED)",
                "summary": (
                    f"{kind_label} packet #{pid:,} enters {ss}'s {kind_label} queue. "
                    f"Shared occupancy updates from {q_before} -> {q_after}/{limit} packets."
                ),
                "detail": (
                    f"{ss}'s {kind_label} sub-queue grew from {c_before} -> {c_after} packets. "
                    f"Total network-wide queued packets after arrival: {journey['network_queue_after_arrival']}."
                ),
            }
        )

    # Stage 4: MAC Scheduling
    if outcome == "Transmitted":
        tx_snap = journey["tx_snapshot"]
        waiting_str = _waiting_summary_text(tx_snap["waiting_by_class"])
        stages.append(
            {
                "stage": 4,
                "name": "MAC Scheduling",
                "node": "MAC SCHEDULER",
                "summary": (
                    f"{scheduler_name} selects {kind_label} packet #{pid:,} from {ss} at "
                    f"t = {journey['tx_start_s']:.4f} s for Frame #{journey['frame']}."
                ),
                "detail": (
                    f"Recorded decision: {journey['scheduler_decision']}. "
                    f"Waiting across {tx_snap['active_ss_count']} active subscriber(s): {waiting_str}."
                ),
            }
        )
    elif outcome == "Overflow drop":
        stages.append(
            {
                "stage": 4,
                "name": "MAC Scheduling",
                "node": "MAC SCHEDULER (BYPASSED)",
                "summary": (
                    f"Packet #{pid:,} was never evaluated by {scheduler_name} because it was "
                    f"dropped on admission at {ss}."
                ),
                "detail": (
                    f"Only admitted packets stored in subscriber queues compete for MAC frame "
                    f"capacity under {scheduler_name}."
                ),
            }
        )
    else:
        end_wait = _waiting_summary_text(journey["end_waiting_by_class"])
        stages.append(
            {
                "stage": 4,
                "name": "MAC Scheduling",
                "node": "MAC SCHEDULER (STILL QUEUED)",
                "summary": (
                    f"Packet #{pid:,} waited at position #{journey['backlog_position']} in {ss}'s "
                    f"{kind_label} queue while {scheduler_name} served higher-priority or earlier packets."
                ),
                "detail": (
                    f"Remaining MAC frame capacity and simulation time ({journey['duration_s']:.2f} s) "
                    f"expired before selection. End-of-run waiting queues: {end_wait}."
                ),
            }
        )

    # Stage 5: Frame Transmission
    if outcome == "Transmitted":
        tx_snap = journey["tx_snapshot"]
        stages.append(
            {
                "stage": 5,
                "name": "Frame Transmission",
                "node": "FRAME TRANSMISSION -> BASE STATION",
                "summary": (
                    f"Packet #{pid:,} ({size_bits:,} bits) transmits inside MAC Frame #{journey['frame']} "
                    f"from {journey['tx_start_s']:.4f} s to {journey['tx_end_s']:.4f} s."
                ),
                "detail": (
                    f"Frame bit usage advances from {tx_snap['frame_used_bits_before']:,} -> "
                    f"{tx_snap['frame_used_bits_after']:,} / {tx_snap['frame_capacity_bits']:,} bits "
                    f"({tx_snap['remaining_frame_bits']:,} bits left in Frame #{journey['frame']})."
                ),
            }
        )
    elif outcome == "Overflow drop":
        stages.append(
            {
                "stage": 5,
                "name": "Frame Transmission",
                "node": "NO FRAME TRANSMISSION",
                "summary": (
                    f"No MAC frame capacity was allocated to packet #{pid:,} because it failed queue admission."
                ),
                "detail": (
                    f"Base Station transmission output does not receive this packet."
                ),
            }
        )
    else:
        stages.append(
            {
                "stage": 5,
                "name": "Frame Transmission",
                "node": "SIMULATION ENDED BEFORE TX",
                "summary": (
                    f"Simulation ended at t = {journey['duration_s']:.4f} s before packet #{pid:,} "
                    f"could fit into a MAC frame."
                ),
                "detail": (
                    f"Packet #{pid:,} was not serialized on the {journey['link_rate_mbps']:g} Mbps link."
                ),
            }
        )

    # Stage 6: Final Result
    if outcome == "Transmitted":
        stages.append(
            {
                "stage": 6,
                "name": "Transmission Result",
                "node": "TRANSMITTED",
                "summary": (
                    f"TRANSMITTED: Packet #{pid:,} reached the Base Station at t = {journey['tx_end_s']:.4f} s "
                    f"with {journey['delay_ms']:.2f} ms total delay."
                ),
                "detail": (
                    f"{ss}'s queue occupancy changed from {journey['tx_queue_before']} -> "
                    f"{journey['tx_queue_after']}/{limit} packets when popped for Frame #{journey['frame']}."
                ),
            }
        )
    elif outcome == "Overflow drop":
        stages.append(
            {
                "stage": 6,
                "name": "Transmission Result",
                "node": "OVERFLOW DROP",
                "summary": (
                    f"OVERFLOW DROP: Packet #{pid:,} was rejected at {ss} ({journey['drop_reason']})."
                ),
                "detail": (
                    f"Queue was full ({q_after}/{limit} packets). Counted in packet loss, not throughput or delay."
                ),
            }
        )
    else:
        stages.append(
            {
                "stage": 6,
                "name": "Transmission Result",
                "node": "BACKLOG AT END",
                "summary": (
                    f"BACKLOG: Packet #{pid:,} was admitted at t = {arr_t:.4f} s and remained queued "
                    f"when simulation ended at {journey['duration_s']:.4f} s."
                ),
                "detail": (
                    f"{ss} ended with {journey['end_ss_total']}/{limit} queued packets. "
                    f"Backlog is reported separately and is neither transmitted nor counted as overflow loss."
                ),
            }
        )

    # Packet Event Timeline (Section 9)
    if outcome == "Transmitted":
        timeline = [
            {
                "step": 1,
                "time": f"{arr_t:.4f} s",
                "title": "Packet generated",
                "note": f"Conceptual visualization stage at trace arrival ({kind_label}, {size_b:,} B)",
                "kind": "conceptual",
                "stage": 1,
            },
            {
                "step": 2,
                "time": f"{arr_t:.4f} s",
                "title": f"Packet arrived at {ss}",
                "note": "Measured arrival log event",
                "kind": "measured",
                "stage": 2,
            },
            {
                "step": 3,
                "time": f"{arr_t:.4f} s",
                "title": f"Admitted into {kind_label} queue",
                "note": f"Measured admission (SS-Q {q_before} -> {q_after}/{limit})",
                "kind": "measured",
                "stage": 3,
            },
            {
                "step": 4,
                "time": f"{journey['tx_start_s']:.4f} s",
                "title": f"{scheduler_name} selected packet (Frame #{journey['frame']})",
                "note": "Measured scheduling / TX start event",
                "kind": "measured",
                "stage": 4,
            },
            {
                "step": 5,
                "time": f"{journey['tx_end_s']:.4f} s",
                "title": f"Transmission completed (delay {journey['delay_ms']:.2f} ms)",
                "note": "Measured TX completion event",
                "kind": "measured",
                "stage": 5,
            },
        ]
    elif outcome == "Overflow drop":
        timeline = [
            {
                "step": 1,
                "time": f"{arr_t:.4f} s",
                "title": "Packet generated",
                "note": f"Conceptual visualization stage at trace arrival ({kind_label}, {size_b:,} B)",
                "kind": "conceptual",
                "stage": 1,
            },
            {
                "step": 2,
                "time": f"{arr_t:.4f} s",
                "title": f"Packet arrived at {ss}",
                "note": "Measured arrival log event",
                "kind": "measured",
                "stage": 2,
            },
            {
                "step": 3,
                "time": f"{arr_t:.4f} s",
                "title": f"Dropped on admission ({journey['drop_reason']})",
                "note": f"Measured drop log event (SS queue full: {q_after}/{limit})",
                "kind": "measured",
                "stage": 3,
            },
            {
                "step": 4,
                "time": "N/A",
                "title": "Not scheduled or transmitted",
                "note": "Conceptual stage: dropped packets do not enter MAC scheduling",
                "kind": "conceptual",
                "stage": 5,
            },
        ]
    else:
        timeline = [
            {
                "step": 1,
                "time": f"{arr_t:.4f} s",
                "title": "Packet generated",
                "note": f"Conceptual visualization stage at trace arrival ({kind_label}, {size_b:,} B)",
                "kind": "conceptual",
                "stage": 1,
            },
            {
                "step": 2,
                "time": f"{arr_t:.4f} s",
                "title": f"Packet arrived at {ss}",
                "note": "Measured arrival log event",
                "kind": "measured",
                "stage": 2,
            },
            {
                "step": 3,
                "time": f"{arr_t:.4f} s",
                "title": f"Admitted into {kind_label} queue",
                "note": f"Measured admission (SS-Q {q_before} -> {q_after}/{limit})",
                "kind": "measured",
                "stage": 3,
            },
            {
                "step": 4,
                "time": f"{journey['duration_s']:.4f} s",
                "title": f"Remained in backlog at simulation end (pos #{journey['backlog_position']})",
                "note": "Measured end-of-run subscriber queue state",
                "kind": "measured",
                "stage": 6,
            },
        ]

    return {"stages": stages, "timeline": timeline}


def build_single_packet_payload(
    journey: Dict[str, Any],
    scheduler_name: str,
    scenario: str,
) -> Dict[str, Any]:
    """Assemble the complete JSON-serializable payload for the single-scheduler animator."""
    content = build_stage_content(journey, scheduler_name)
    outcome = journey["outcome"]
    tx_snap = journey["tx_snapshot"]

    # Queue counts shown at Stage 3 (admission) and Stage 4/5 (TX or end)
    adm_classes = journey["ss_class_after_arrival"]
    if outcome == "Transmitted" and tx_snap is not None:
        sched_classes = tx_snap["ss_class_before_tx"]
        post_tx_classes = tx_snap["ss_class_after_tx"]
        waiting_classes = tx_snap["waiting_by_class"]
        frame_used_before = tx_snap["frame_used_bits_before"]
        frame_used_after = tx_snap["frame_used_bits_after"]
        remaining_bits = tx_snap["remaining_frame_bits"]
        active_ss = tx_snap["active_ss_count"]
    elif outcome == "Backlog at end":
        sched_classes = journey["end_ss_class_queues"] or adm_classes
        post_tx_classes = sched_classes
        waiting_classes = journey["end_waiting_by_class"] or {"voice": 0, "video": 0, "data": 0}
        frame_used_before = 0
        frame_used_after = 0
        remaining_bits = journey["frame_capacity_bits"]
        active_ss = 1
    else:
        sched_classes = adm_classes
        post_tx_classes = adm_classes
        waiting_classes = {"voice": 0, "video": 0, "data": 0}
        frame_used_before = 0
        frame_used_after = 0
        remaining_bits = journey["frame_capacity_bits"]
        active_ss = 0

    return {
        "scenario": scenario,
        "scheduler": scheduler_name,
        "scheduler_color": SCHEDULER_ACCENTS.get(scheduler_name, "#38bdf8"),
        "packet_id": journey["packet_id"],
        "subscriber_id": journey["subscriber_id"],
        "subscriber_label": journey["subscriber_label"],
        "traffic_type": journey["traffic_type"],
        "traffic_label": journey["traffic_label"],
        "traffic_color": TRAFFIC_META[journey["traffic_type"]]["color"],
        "size_bytes": journey["size_bytes"],
        "size_bits": journey["size_bits"],
        "priority": journey["priority"],
        "arrival_time_s": journey["arrival_time_s"],
        "queue_limit": journey["queue_limit"],
        "duration_s": journey["duration_s"],
        "frame_capacity_bits": journey["frame_capacity_bits"],
        "link_rate_mbps": journey["link_rate_mbps"],
        "ss_queue_before_arrival": journey["ss_queue_before_arrival"],
        "ss_queue_after_arrival": journey["ss_queue_after_arrival"],
        "ss_class_before_arrival": journey["ss_class_before_arrival"],
        "ss_class_after_arrival": adm_classes,
        "sched_classes": sched_classes,
        "post_tx_classes": post_tx_classes,
        "waiting_classes": waiting_classes,
        "active_ss_count": active_ss,
        "outcome": outcome,
        "frame": journey["frame"],
        "tx_start_s": journey["tx_start_s"],
        "tx_end_s": journey["tx_end_s"],
        "tx_duration_ms": journey["tx_duration_ms"],
        "delay_ms": journey["delay_ms"],
        "scheduler_decision": journey["scheduler_decision"],
        "tx_queue_before": journey["tx_queue_before"],
        "tx_queue_after": journey["tx_queue_after"],
        "frame_used_bits_before": frame_used_before,
        "frame_used_bits_after": frame_used_after,
        "remaining_frame_bits": remaining_bits,
        "drop_reason": journey["drop_reason"],
        "backlog_position": journey["backlog_position"],
        "end_ss_total": journey["end_ss_total"],
        "stages": content["stages"],
        "timeline": content["timeline"],
    }


def build_comparison_payload(
    packet_id: int,
    journeys_by_scheduler: Dict[str, Dict[int, Dict[str, Any]]],
    scenario: str,
    scenario_summary: pd.DataFrame | None = None,
) -> Dict[str, Any]:
    """Assemble a 4-scheduler synchronized comparison payload for the same packet_id."""
    metrics_by_alg: Dict[str, Dict[str, Any]] = {}
    if scenario_summary is not None and not scenario_summary.empty:
        for _, row in scenario_summary.iterrows():
            metrics_by_alg[str(row["algorithm"])] = {
                "throughput_mbps": float(row["throughput_mbps"]),
                "average_delay_ms": float(row["average_delay_ms"]),
                "packet_loss_percent": float(row["packet_loss_percent"]),
                "jain_fairness": float(row["jain_fairness"]),
                "delivered_bytes": int(row["delivered_bytes"]),
            }

    lanes = []
    common = None
    for sched_name, journeys in journeys_by_scheduler.items():
        j = journeys[packet_id]
        if common is None:
            common = j
        outcome = j["outcome"]
        if outcome == "Transmitted":
            queue_info = (
                f"Arr {j['ss_queue_before_arrival']}->{j['ss_queue_after_arrival']} · "
                f"TX {j['tx_queue_before']}->{j['tx_queue_after']}/{j['queue_limit']}"
            )
            decision_text = j["scheduler_decision"] or "Selected for transmission"
        elif outcome == "Overflow drop":
            queue_info = f"Full {j['ss_queue_after_arrival']}/{j['queue_limit']} (Dropped)"
            decision_text = f"Rejected on admission ({j['drop_reason']})"
        else:
            queue_info = (
                f"Arr {j['ss_queue_before_arrival']}->{j['ss_queue_after_arrival']} · "
                f"End {j['end_ss_total']}/{j['queue_limit']}"
            )
            decision_text = f"Queued at pos #{j['backlog_position']} when simulation ended"

        lanes.append(
            {
                "scheduler": sched_name,
                "scheduler_color": SCHEDULER_ACCENTS.get(sched_name, "#38bdf8"),
                "outcome": outcome,
                "frame": j["frame"],
                "tx_start_s": j["tx_start_s"],
                "tx_end_s": j["tx_end_s"],
                "delay_ms": j["delay_ms"],
                "queue_info": queue_info,
                "decision": decision_text,
                "ss_queue_before": j["ss_queue_before_arrival"],
                "ss_queue_after": j["ss_queue_after_arrival"],
                "queue_limit": j["queue_limit"],
                "scenario_metrics": metrics_by_alg.get(sched_name),
            }
        )

    assert common is not None
    # Build concise comparison summary insight
    tx_lanes = [lane for lane in lanes if lane["outcome"] == "Transmitted"]
    drop_lanes = [lane for lane in lanes if lane["outcome"] == "Overflow drop"]
    backlog_lanes = [lane for lane in lanes if lane["outcome"] == "Backlog at end"]

    parts = []
    if tx_lanes:
        fastest = min(tx_lanes, key=lambda x: x["delay_ms"])
        slowest = max(tx_lanes, key=lambda x: x["delay_ms"])
        if len(tx_lanes) > 1 and fastest["scheduler"] != slowest["scheduler"]:
            parts.append(
                f"{fastest['scheduler']} delivered packet #{packet_id:,} earliest "
                f"(Frame #{fastest['frame']}, {fastest['delay_ms']:.2f} ms), while "
                f"{slowest['scheduler']} delivered it at {slowest['delay_ms']:.2f} ms "
                f"(Frame #{slowest['frame']})."
            )
        else:
            parts.append(
                f"{fastest['scheduler']} transmitted packet #{packet_id:,} in Frame #{fastest['frame']} "
                f"with {fastest['delay_ms']:.2f} ms delay."
            )
    if drop_lanes:
        names = ", ".join(x["scheduler"] for x in drop_lanes)
        parts.append(f"Dropped on admission (queue overflow) under: {names}.")
    if backlog_lanes:
        names = ", ".join(x["scheduler"] for x in backlog_lanes)
        parts.append(f"Remained in end-of-run backlog under: {names}.")

    return {
        "scenario": scenario,
        "packet_id": common["packet_id"],
        "subscriber_id": common["subscriber_id"],
        "subscriber_label": common["subscriber_label"],
        "traffic_type": common["traffic_type"],
        "traffic_label": common["traffic_label"],
        "traffic_color": TRAFFIC_META[common["traffic_type"]]["color"],
        "size_bytes": common["size_bytes"],
        "size_bits": common["size_bits"],
        "priority": common["priority"],
        "arrival_time_s": common["arrival_time_s"],
        "duration_s": common["duration_s"],
        "comparison_insight": " ".join(parts),
        "lanes": lanes,
    }


def _ascii_table(headers: List[str], rows: List[List[str]], widths: List[int]) -> List[str]:
    border = "  +" + "+".join("-" * (w + 2) for w in widths) + "+"

    def fmt_line(vals: List[str]) -> str:
        return "  | " + " | ".join(str(v).ljust(w) for v, w in zip(vals, widths)) + " |"

    lines = [border, fmt_line(headers), border]
    for r in rows:
        lines.append(fmt_line(r))
    lines.append(border)
    return lines


def format_terminal_scenario_summary(
    scenario: str,
    scen_summary: pd.DataFrame,
    scen_class: pd.DataFrame,
    replay_flow: pd.DataFrame,
    replay_scheduler: str = "Weighted Priority",
) -> str:
    """Format a scenario's results in the exact terminal summary layout."""
    alg_order = ["FCFS", "Round Robin", "Strict Priority", "Weighted Priority"]
    first = scen_summary.iloc[0]
    users = int(first["subscribers"])
    intensity = float(first["traffic_intensity"])
    expected_load = float(first["expected_offered_load_mbps"])

    lines = [
        f"{scenario}: subscribers={users}, intensity={intensity:.2f}, expected load={expected_load:.3f} Mbps",
        "",
        "  Scheduler comparison:",
    ]
    comp_rows = []
    for alg in alg_order:
        sub = scen_summary[scen_summary["algorithm"] == alg]
        if sub.empty:
            continue
        r = sub.iloc[0]
        comp_rows.append(
            [
                alg,
                f"{float(r['throughput_mbps']):.3f}",
                f"{int(r['delivered_bytes']):,}",
                f"{float(r['average_delay_ms']):.2f}",
                f"{float(r['packet_loss_percent']):.2f}",
                f"{float(r['jain_fairness']):.3f}",
            ]
        )
    lines.extend(
        _ascii_table(
            ["Algorithm", "Throughput Mbps", "Bytes sent", "Delay ms", "Loss %", "Fairness"],
            comp_rows,
            [18, 16, 12, 10, 9, 9],
        )
    )

    lines.extend(
        [
            "",
            "  Payload bytes (generated trace is shared; sent bytes vary by scheduler):",
        ]
    )
    payload_rows = []
    for kind in ("voice", "video", "data"):
        k_rows = scen_class[scen_class["traffic_type"] == kind]
        if k_rows.empty:
            continue
        common = k_rows.iloc[0]
        tx_vals = []
        for alg in alg_order:
            a_row = k_rows[k_rows["algorithm"] == alg]
            tx_vals.append(f"{int(a_row.iloc[0]['transmitted_bytes']):,}" if not a_row.empty else "0")
        payload_rows.append(
            [
                kind,
                f"{int(common['generated_packets']):,}",
                f"{int(common['generated_bytes']):,}",
                *tx_vals,
            ]
        )
    lines.extend(
        _ascii_table(
            ["Class", "Gen pkts", "Gen bytes", "FCFS tx B", "RR tx B", "Strict tx B", "Weighted tx B"],
            payload_rows,
            [8, 9, 12, 11, 10, 12, 14],
        )
    )

    tx_events = replay_flow[replay_flow["outcome"] == "Transmitted"] if not replay_flow.empty else replay_flow
    lines.append("")
    lines.append(f"  Packet-transfer replay: {scenario} / {replay_scheduler} (recorded simulator events)")
    if tx_events.empty:
        lines.append("    No transmitted packets recorded for this scenario.")
    else:
        count = min(4, len(tx_events))
        indices = sorted({round(i * (len(tx_events) - 1) / max(1, count - 1)) for i in range(count)})
        for idx in indices:
            ev = tx_events.iloc[idx]
            q_info = ""
            if "tx_queue_before" in ev and pd.notna(ev.get("tx_queue_before")):
                q_info = f" | queue {int(ev['tx_queue_before'])}->{int(ev['tx_queue_after'])}"
            elif pd.notna(ev.get("subscriber_queue_after_arrival")):
                q_info = f" | SS-Q after arrival={int(ev['subscriber_queue_after_arrival'])}"
            lines.append(
                f"    SS-{int(ev['subscriber_id']):02d} [{str(ev['traffic_type']).upper()} queue] "
                f"-- pkt {int(ev['packet_id'])} ({int(ev['size_bytes'])} B) --> BS "
                f"| frame {int(ev['frame'])} | t={float(ev['transmit_time_s']):.4f}s{q_info}"
            )
    return "\n".join(lines)
