"""Local Streamlit dashboard for configuring and inspecting MAC packet flow."""
from __future__ import annotations

import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import SimulationConfig
from wimax_mac.schedulers import (
    FIFOScheduler,
    PriorityScheduler,
    RoundRobinScheduler,
    WeightedPriorityScheduler,
)
from wimax_mac.simulation import generate_trace, run_simulation


st.set_page_config(page_title="WiMAX MAC Lab", page_icon="📡", layout="wide")

ALGORITHMS = {
    "FIFO": FIFOScheduler,
    "Round Robin": RoundRobinScheduler,
    "Strict Priority": PriorityScheduler,
    "Weighted Priority": WeightedPriorityScheduler,
}
ALGORITHM_COLORS = {
    "FIFO": "#2563eb",
    "Round Robin": "#f59e0b",
    "Strict Priority": "#10b981",
    "Weighted Priority": "#a855f7",
}
TRAFFIC_COLORS = {"voice": "#e11d48", "video": "#2563eb", "data": "#059669"}
DEFAULT_LEVELS = pd.DataFrame(
    [
        {"Traffic level": "Low", "Intensity multiplier": 0.5, "Run": True},
        {"Traffic level": "Moderate", "Intensity multiplier": 1.0, "Run": True},
        {"Traffic level": "High", "Intensity multiplier": 1.5, "Run": True},
    ]
)


def packet_flow_frame(bs) -> pd.DataFrame:
    """Join generated/admitted packets to their real transmit/drop/backlog result."""
    tx_by_id = {event["packet_id"]: event for event in bs.transmission_log}
    drop_by_id = {event["packet_id"]: event for event in bs.drop_log}
    backlog_by_id = {}
    for sid, station in bs.subscribers.items():
        for queue in station.queues.values():
            for packet in queue:
                backlog_by_id[packet.packet_id] = station.queued_packets()

    rows = []
    for arrival in bs.arrival_log:
        packet_id = arrival["packet_id"]
        tx = tx_by_id.get(packet_id)
        drop = drop_by_id.get(packet_id)
        if tx:
            outcome = "Transmitted"
        elif drop:
            outcome = "Overflow drop"
        elif not arrival["admitted"]:
            outcome = "Rejected"
        else:
            outcome = "Backlog at end"
        rows.append(
            {
                "packet_id": packet_id,
                "subscriber_id": arrival["subscriber_id"],
                "traffic_type": arrival["traffic_type"],
                "size_bytes": arrival["size_bytes"],
                "arrival_time_s": arrival["time_s"],
                "admitted": arrival["admitted"],
                "queue_after_arrival": arrival["queue_length_after"],
                "outcome": outcome,
                "transmit_time_s": tx["time_s"] if tx else None,
                "frame": tx["frame"] if tx else None,
                "delay_ms": tx["delay_ms"] if tx else None,
                "queue_before_tx": tx["queue_before"] if tx else None,
                "queue_after_tx": tx["queue_after"] if tx else None,
                "scheduler_decision": tx["decision"] if tx else None,
                "drop_reason": drop["reason"] if drop else None,
                "final_subscriber_queue": backlog_by_id.get(packet_id),
            }
        )
    return pd.DataFrame(rows)


def run_levels(levels, base, algorithms, weights):
    summary_rows = []
    bundles = {}
    arrival_frames = {}
    total_runs = len(levels) * len(algorithms)
    progress = st.progress(0, text="Preparing simulations...")
    run_number = 0

    for level in levels:
        scenario = str(level["Traffic level"]).strip()
        intensity = float(level["Intensity multiplier"])
        cfg = SimulationConfig(
            num_subscribers=base["subscribers"],
            duration_s=base["duration_s"],
            frame_duration_s=base["frame_ms"] / 1000,
            link_rate_bps=base["capacity_mbps"] * 1_000_000,
            queue_limit_packets_per_ss=base["queue_limit"],
            seed=base["seed"],
            traffic_intensity=intensity,
            delay_threshold_ms=base["delay_threshold_ms"],
        )
        cfg.traffic.voice_pps = base["voice_pps"]
        cfg.traffic.video_pps = base["video_pps"]
        cfg.traffic.data_pps = base["data_pps"]
        cfg.traffic.voice_size_bytes = base["voice_bytes"]
        cfg.traffic.video_size_bytes = base["video_bytes"]
        cfg.traffic.data_size_bytes = base["data_bytes"]
        cfg.weighted_priorities = weights.copy()

        trace = generate_trace(cfg)
        scenario_arrivals = None
        for algorithm in algorithms:
            factory = ALGORITHMS[algorithm]
            scheduler = factory(weights) if algorithm == "Weighted Priority" else factory()
            result, bs = run_simulation(cfg, scheduler, trace)
            scalar = {key: value for key, value in result.items() if not isinstance(value, (dict, list))}
            scalar["scenario"] = scenario
            scalar["traffic_intensity"] = intensity
            summary_rows.append(scalar)

            if scenario_arrivals is None:
                scenario_arrivals = pd.DataFrame(bs.arrival_log)
            bundles[(scenario, algorithm)] = {
                "flow": packet_flow_frame(bs),
                "queue_history": pd.DataFrame(bs.queue_history),
                "subscribers": pd.DataFrame(result["per_subscriber"]),
                "classes": pd.DataFrame(result["per_traffic_class"]),
            }
            run_number += 1
            progress.progress(run_number / total_runs, text=f"Simulating {scenario} with {algorithm}...")
        arrival_frames[scenario] = scenario_arrivals if scenario_arrivals is not None else pd.DataFrame()

    progress.empty()
    return pd.DataFrame(summary_rows), bundles, arrival_frames


def topology_figure(subscribers: pd.DataFrame, last_tx_sid: int | None):
    count = max(1, len(subscribers))
    angles = [2 * math.pi * i / count for i in range(count)]
    xs = [math.cos(angle) for angle in angles]
    ys = [math.sin(angle) for angle in angles]
    fig = go.Figure()
    for x, y in zip(xs, ys):
        fig.add_trace(
            go.Scatter(
                x=[0, x], y=[0, y], mode="lines",
                line={"color": "#cbd5e1", "width": 1},
                hoverinfo="skip", showlegend=False,
            )
        )
    fig.add_trace(
        go.Scatter(
            x=[0], y=[0], mode="markers+text", text=["BASE STATION"],
            textposition="bottom center", name="Base station",
            marker={"size": 25, "symbol": "diamond", "color": "#0f172a"},
        )
    )
    hover = []
    for row in subscribers.itertuples():
        status = "Last shown transmission" if row.subscriber_id == last_tx_sid else "Connected"
        hover.append(
            f"SS-{row.subscriber_id:02d}<br>{status}<br>Queue: {row.queue_occupancy} packets"
            f"<br>Delivered rate: {row.throughput_mbps:.3f} Mbps"
            f"<br>Dropped: {row.dropped_packets}"
        )
    fig.add_trace(
        go.Scatter(
            x=xs, y=ys, mode="markers+text",
            text=[f"SS-{sid:02d}" for sid in subscribers.subscriber_id],
            textposition="top center", name="Subscribers", hovertext=hover,
            hoverinfo="text", marker={
                "size": [14 + min(18, q / 5) for q in subscribers.queue_occupancy],
                "color": subscribers.queue_occupancy, "colorscale": "YlOrRd",
                "showscale": True, "colorbar": {"title": "Queued packets"},
                "line": {"color": "#334155", "width": [3 if sid == last_tx_sid else 1 for sid in subscribers.subscriber_id]},
            },
        )
    )
    fig.update_layout(
        height=490, margin={"l": 10, "r": 10, "t": 28, "b": 10},
        showlegend=False, plot_bgcolor="white", paper_bgcolor="white",
    )
    fig.update_xaxes(visible=False, range=[-1.35, 1.35])
    fig.update_yaxes(visible=False, range=[-1.25, 1.25], scaleanchor="x")
    return fig


def style_page():
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.7rem; padding-bottom: 3rem; max-width: 1450px;}
        [data-testid="stMetric"] {background: #f8fafc; border: 1px solid #e2e8f0;
          border-radius: 12px; padding: 14px 16px;}
        div[data-testid="stTabs"] button {font-weight: 600;}
        </style>
        """,
        unsafe_allow_html=True,
    )


style_page()
st.title("WiMAX MAC Simulation Lab")
st.caption("Configure traffic, compare schedulers on identical packet traces, and inspect actual packet paths.")
st.info("This is a WiMAX-inspired MAC-level simulation. It models packet queues and frame service, not the WiMAX physical layer.", icon="📡")

with st.sidebar:
    st.header("Network configuration")
    subscribers = st.slider("Subscriber stations", 5, 50, 10)
    capacity_mbps = st.number_input("Base station capacity (Mbps)", min_value=0.1, max_value=100.0, value=10.0, step=0.5)
    duration_s = st.slider("Simulation duration (seconds)", 0.2, 8.0, 2.0, 0.2)
    frame_ms = st.select_slider("MAC frame duration (ms)", options=[2.5, 5.0, 10.0, 20.0], value=5.0)
    queue_limit = st.number_input("Queue capacity per subscriber (packets)", min_value=1, max_value=2000, value=210, step=10)
    seed = st.number_input("Random seed", min_value=0, max_value=2_147_483_647, value=2026, step=1)

    st.subheader("Traffic profile per subscriber")
    voice_pps = st.number_input("Voice rate (packets/s)", min_value=0.0, max_value=1000.0, value=35.0, step=1.0)
    voice_bytes = st.number_input("Voice packet size (bytes)", min_value=1, max_value=10000, value=160, step=10)
    video_pps = st.number_input("Video rate (packets/s)", min_value=0.0, max_value=2000.0, value=80.0, step=1.0)
    video_bytes = st.number_input("Video packet size (bytes)", min_value=1, max_value=10000, value=1200, step=100)
    data_pps = st.number_input("Data rate (packets/s)", min_value=0.0, max_value=1000.0, value=18.0, step=1.0)
    data_bytes = st.number_input("Data packet size (bytes)", min_value=1, max_value=10000, value=1500, step=100)
    delay_threshold = st.number_input("Delay threshold for analysis (ms)", min_value=1.0, max_value=10000.0, value=100.0, step=10.0)

    st.subheader("Weighted Priority class weights")
    weight_voice = st.number_input("Voice weight", 1, 20, 5)
    weight_video = st.number_input("Video weight", 1, 20, 3)
    weight_data = st.number_input("Data weight", 1, 20, 1)

st.header("1. Add traffic levels")
st.write("Edit the intensity multipliers or add rows in the table. Each level is run separately; all selected schedulers in a level share its trace.")
if "traffic_levels" not in st.session_state:
    st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
levels = st.data_editor(
    st.session_state.traffic_levels,
    num_rows="dynamic",
    use_container_width=True,
    hide_index=True,
    column_config={
        "Traffic level": st.column_config.TextColumn("Traffic level", required=True),
        "Intensity multiplier": st.column_config.NumberColumn("Intensity multiplier", min_value=0.01, max_value=10.0, step=0.05, format="%.2f", required=True),
        "Run": st.column_config.CheckboxColumn("Run", default=True),
    },
    key="traffic_level_editor",
)
st.session_state.traffic_levels = levels
st.caption("Intensity multiplies each traffic class's packet arrival rate. For example, 1.50 generates packets at 150% of the configured base rates; packet sizes stay the same.")

left, right = st.columns([1.3, 1])
with left:
    algorithms = st.multiselect(
        "Schedulers to compare", list(ALGORITHMS),
        default=list(ALGORITHMS),
        help="Every selected scheduler receives the same generated packet trace for a fair comparison.",
    )
with right:
    flow_sample_limit = st.slider("Packet examples per outcome", 5, 100, 20, 5)

run_clicked = st.button("Run selected traffic levels", type="primary", use_container_width=True)
if run_clicked:
    selected_levels = levels.copy()
    selected_levels["Traffic level"] = selected_levels["Traffic level"].fillna("").astype(str).str.strip()
    selected_levels["Intensity multiplier"] = pd.to_numeric(selected_levels["Intensity multiplier"], errors="coerce")
    selected_levels = selected_levels[
        selected_levels["Run"].fillna(False)
        & (selected_levels["Traffic level"] != "")
        & selected_levels["Intensity multiplier"].notna()
        & (selected_levels["Intensity multiplier"] > 0)
    ]
    if selected_levels.empty:
        st.error("Add or enable at least one traffic level with an intensity greater than zero.")
    elif not algorithms:
        st.error("Select at least one scheduler.")
    elif len(selected_levels) > 8:
        st.error("Run at most 8 levels at a time to keep the dashboard responsive.")
    else:
        base = {
            "subscribers": subscribers, "capacity_mbps": float(capacity_mbps),
            "duration_s": float(duration_s), "frame_ms": float(frame_ms),
            "queue_limit": int(queue_limit), "seed": int(seed),
            "voice_pps": float(voice_pps), "voice_bytes": int(voice_bytes),
            "video_pps": float(video_pps), "video_bytes": int(video_bytes),
            "data_pps": float(data_pps), "data_bytes": int(data_bytes),
            "delay_threshold_ms": float(delay_threshold),
        }
        weights = {"voice": int(weight_voice), "video": int(weight_video), "data": int(weight_data)}
        with st.spinner("Running packet-level simulations..."):
            summary, bundles, arrival_frames = run_levels(selected_levels.to_dict("records"), base, algorithms, weights)
        st.session_state.simulation_run = {
            "summary": summary, "bundles": bundles, "arrivals": arrival_frames,
            "base": base, "weights": weights, "flow_sample_limit": flow_sample_limit,
        }

if "simulation_run" not in st.session_state:
    st.markdown("""<div style="padding:1rem 1.2rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px">
    <b>Start here</b><br>Set the network parameters, edit the traffic-level table, select schedulers, then press <i>Run selected traffic levels</i>.
    </div>""", unsafe_allow_html=True)
    st.stop()

run = st.session_state.simulation_run
summary = run["summary"]
bundles = run["bundles"]
arrivals = run["arrivals"]

st.header("2. Compare performance")
scenario = st.selectbox("Traffic level to inspect", summary["scenario"].drop_duplicates().tolist())
scenario_summary = summary[summary.scenario == scenario]
chart_tab, delay_tab, loss_tab, fairness_tab = st.tabs(["Throughput", "Delay", "Packet loss", "Fairness"])
with chart_tab:
    st.plotly_chart(px.line(scenario_summary, x="algorithm", y="throughput_mbps", color="algorithm", markers=True,
        color_discrete_map=ALGORITHM_COLORS, title=f"Successfully delivered throughput — {scenario}"), use_container_width=True)
with delay_tab:
    st.plotly_chart(px.bar(scenario_summary, x="algorithm", y="average_delay_ms", color="algorithm",
        color_discrete_map=ALGORITHM_COLORS, title=f"Average packet delay — {scenario}"), use_container_width=True)
with loss_tab:
    st.plotly_chart(px.bar(scenario_summary, x="algorithm", y="packet_loss_percent", color="algorithm",
        color_discrete_map=ALGORITHM_COLORS, text_auto=".2f", title=f"Queue overflow loss (%) — {scenario}"), use_container_width=True)
    st.caption("Loss is queue overflow drops divided by generated packets. Packets still queued at the end are backlog, not drops.")
with fairness_tab:
    st.plotly_chart(px.bar(scenario_summary, x="algorithm", y="jain_fairness", color="algorithm",
        color_discrete_map=ALGORITHM_COLORS, title=f"Jain subscriber throughput fairness — {scenario}"), use_container_width=True)

st.dataframe(
    scenario_summary[["algorithm", "generated_packets", "delivered_packets", "delivered_bytes", "dropped_packets", "queued_at_end", "offered_load_mbps", "throughput_mbps", "average_delay_ms", "p95_delay_ms", "packet_loss_percent", "jain_fairness"]],
    hide_index=True, use_container_width=True,
    column_config={
        "algorithm": "Scheduler", "generated_packets": "Generated", "delivered_packets": "Transmitted",
        "delivered_bytes": "Bytes delivered", "dropped_packets": "Dropped", "queued_at_end": "Backlog",
        "offered_load_mbps": st.column_config.NumberColumn("Actual offered Mbps", format="%.3f"),
        "throughput_mbps": st.column_config.NumberColumn("Throughput Mbps", format="%.3f"),
        "average_delay_ms": st.column_config.NumberColumn("Mean delay ms", format="%.2f"),
        "p95_delay_ms": st.column_config.NumberColumn("P95 delay ms", format="%.2f"),
        "packet_loss_percent": st.column_config.NumberColumn("Loss %", format="%.2f"),
        "jain_fairness": st.column_config.NumberColumn("Fairness", format="%.3f"),
    },
)
st.download_button("Download comparison CSV", summary.to_csv(index=False), "simulation_comparison.csv", "text/csv")

st.header("3. Inspect network and packet flow")
inspect_col, inspect_algo_col = st.columns(2)
with inspect_col:
    inspect_scenario = st.selectbox("Scenario", summary.scenario.drop_duplicates().tolist(), key="inspect_scenario")
with inspect_algo_col:
    algorithms_for_scenario = summary.loc[summary.scenario == inspect_scenario, "algorithm"].tolist()
    inspect_algorithm = st.selectbox("Scheduler", algorithms_for_scenario, key="inspect_algorithm")
bundle = bundles[(inspect_scenario, inspect_algorithm)]
scenario_arrivals = arrivals[inspect_scenario]
scenario_config = summary[(summary.scenario == inspect_scenario) & (summary.algorithm == inspect_algorithm)].iloc[0]
flow = bundle["flow"]
last_tx = flow[flow.outcome == "Transmitted"].sort_values("transmit_time_s").tail(1)
last_tx_sid = int(last_tx.iloc[0].subscriber_id) if not last_tx.empty else None

metric_cols = st.columns(5)
metric_cols[0].metric("Generated packets", f"{int(scenario_config.generated_packets):,}")
metric_cols[1].metric("Transmitted packets", f"{int(scenario_config.delivered_packets):,}")
metric_cols[2].metric("Dropped packets", f"{int(scenario_config.dropped_packets):,}")
metric_cols[3].metric("Backlog", f"{int(scenario_config.queued_at_end):,}")
metric_cols[4].metric("Delivered throughput", f"{scenario_config.throughput_mbps:.3f} Mbps")

topology_col, queue_col = st.columns([1.1, 1])
with topology_col:
    st.subheader("Base station topology")
    st.plotly_chart(topology_figure(bundle["subscribers"], last_tx_sid), use_container_width=True)
    st.caption("Node color/size show end-of-run queue occupancy. The outlined node sent the last recorded packet.")
with queue_col:
    st.subheader("Queue occupancy during the run")
    queue_history = bundle["queue_history"].melt(id_vars="time_s", var_name="traffic_type", value_name="queued_packets")
    st.plotly_chart(px.area(queue_history, x="time_s", y="queued_packets", color="traffic_type",
        color_discrete_map=TRAFFIC_COLORS, title="Queued packets by class"), use_container_width=True)
    st.subheader("Traffic arrivals")
    if not scenario_arrivals.empty:
        st.plotly_chart(px.histogram(scenario_arrivals, x="time_s", color="traffic_type", nbins=35,
            barmode="overlay", opacity=0.72, color_discrete_map=TRAFFIC_COLORS,
            title="Generated packets over simulation time"), use_container_width=True)

st.subheader("Packet-flow replay")
if flow.empty:
    st.info("No packet arrivals were generated for this run.")
else:
    state_options = ["All outcomes"] + flow.outcome.drop_duplicates().tolist()
    selected_state = st.selectbox("Filter packet outcomes", state_options)
    view = flow if selected_state == "All outcomes" else flow[flow.outcome == selected_state]
    packet_index = st.slider("Packet from arrival trace", 0, len(flow) - 1, 0, key="packet_replay_index")
    packet = flow.iloc[packet_index]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Packet", f"#{int(packet.packet_id)}")
    c2.metric("Subscriber", f"SS-{int(packet.subscriber_id):02d}")
    c3.metric("Class / size", f"{packet.traffic_type.title()} / {int(packet.size_bytes)} B")
    c4.metric("Outcome", packet.outcome)
    admitted_text = f"admitted to queue (occupancy {int(packet.queue_after_arrival)})" if packet.admitted else "rejected at admission"
    flow_steps = [f"{packet.arrival_time_s:.6f}s  packet arrived at base station; {admitted_text}"]
    if packet.outcome == "Transmitted":
        flow_steps.append(f"{packet.transmit_time_s:.6f}s  scheduler selected it in frame {int(packet.frame)}; queue {int(packet.queue_before_tx)} -> {int(packet.queue_after_tx)}")
        flow_steps.append(f"{packet.transmit_time_s + packet.delay_ms/1000:.6f}s  transmission completed; delay {packet.delay_ms:.3f} ms")
        st.caption(f"Scheduler decision: {packet.scheduler_decision}")
    elif packet.outcome in ("Overflow drop", "Rejected"):
        flow_steps.append(f"{packet.arrival_time_s:.6f}s  packet dropped: {packet.drop_reason or 'subscriber buffer full'}")
    else:
        flow_steps.append(f"{run['base']['duration_s']:.6f}s  simulation ended with this packet still queued")
    st.code("\n".join(flow_steps), language="text")
    visible_columns = ["packet_id", "subscriber_id", "traffic_type", "size_bytes", "arrival_time_s", "admitted", "outcome", "transmit_time_s", "frame", "delay_ms", "scheduler_decision"]
    st.dataframe(view[visible_columns].head(500), hide_index=True, use_container_width=True)
    st.caption(f"Showing up to 500 of {len(view):,} matching packets. The download contains the full flow log.")
    st.download_button(
        "Download complete packet-flow CSV", flow.to_csv(index=False),
        f"{inspect_scenario.lower().replace(' ', '_')}_{inspect_algorithm.lower().replace(' ', '_')}_packet_flow.csv",
        "text/csv",
    )

st.header("Traffic-class and subscriber analysis")
class_df = bundle["classes"]
class_col, subscriber_col = st.columns(2)
with class_col:
    st.subheader("Class service")
    st.plotly_chart(px.bar(class_df, x="traffic_type", y="throughput_mbps", color="traffic_type",
        color_discrete_map=TRAFFIC_COLORS, title="Delivered throughput by traffic class"), use_container_width=True)
    st.dataframe(class_df, hide_index=True, use_container_width=True)
with subscriber_col:
    st.subheader("Subscriber service")
    subscribers_df = bundle["subscribers"]
    st.plotly_chart(px.bar(subscribers_df, x="subscriber_id", y="throughput_mbps", color="queue_occupancy",
        title="Delivered throughput by subscriber", labels={"subscriber_id": "Subscriber station", "queue_occupancy": "Packets queued"}), use_container_width=True)
    st.dataframe(subscribers_df, hide_index=True, use_container_width=True)

st.caption("Fairness measures equality of subscriber throughput. It does not guarantee that voice, video, or data QoS targets were met.")
