"""Local dashboard for comparing WiMAX-inspired MAC schedulers and packet flow."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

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
        {"Traffic level": "Low", "Intensity": 0.5, "Run": True},
        {"Traffic level": "Moderate", "Intensity": 1.0, "Run": True},
        {"Traffic level": "High", "Intensity": 1.5, "Run": True},
    ]
)


def packet_flow_frame(bs) -> pd.DataFrame:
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
                "frame": tx["frame"] if tx else None,
                "delay_ms": tx["delay_ms"] if tx else None,
                "scheduler_decision": tx["decision"] if tx else None,
                "drop_reason": drop["reason"] if drop else None,
            }
        )
    return pd.DataFrame(rows)


def simulate_levels(levels, settings):
    rows, class_rows, bundles = [], [], {}
    total_runs = len(levels) * len(ALGORITHMS)
    progress = st.progress(0, text="Running the selected traffic levels...")
    completed = 0
    for level in levels:
        scenario = str(level["Traffic level"]).strip()
        intensity = float(level["Intensity"])
        config = SimulationConfig(
            num_subscribers=settings["subscribers"],
            duration_s=settings["duration_s"],
            link_rate_bps=settings["capacity_mbps"] * 1_000_000,
            queue_limit_packets_per_ss=settings["queue_limit"],
            seed=settings["seed"],
            traffic_intensity=intensity,
        )
        trace = generate_trace(config)
        for name, factory in ALGORITHMS.items():
            scheduler = factory(config.weighted_priorities) if name == "Weighted Priority" else factory()
            result, station = run_simulation(config, scheduler, trace)
            summary = {key: value for key, value in result.items() if not isinstance(value, (dict, list))}
            summary.update(scenario=scenario, traffic_intensity=intensity)
            rows.append(summary)
            for traffic in result["per_traffic_class"]:
                class_rows.append({**traffic, "scenario": scenario, "algorithm": name})
            bundles[(scenario, name)] = packet_flow_frame(station)
            completed += 1
            progress.progress(completed / total_runs, text=f"{scenario}: {name} ({completed}/{total_runs})")
    progress.empty()
    return pd.DataFrame(rows), pd.DataFrame(class_rows), bundles


def save_run_artifacts(summary, class_summary, flows, settings):
    """Save the web run's measurements, packet event records, and interactive graph."""
    run_dir = Path("results/streamlit") / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    run_dir.mkdir(parents=True, exist_ok=False)
    summary.to_csv(run_dir / "comparison.csv", index=False)
    class_summary.to_csv(run_dir / "traffic_class_summary.csv", index=False)
    all_flows = []
    for (scenario, algorithm), frame in flows.items():
        all_flows.append(frame.assign(scenario=scenario, scheduler=algorithm))
        safe_scenario = scenario.lower().replace(" ", "_")
        safe_algorithm = algorithm.lower().replace(" ", "_")
        frame.to_csv(run_dir / f"{safe_scenario}_{safe_algorithm}_packet_flow.csv", index=False)
    combined = pd.concat(all_flows, ignore_index=True) if all_flows else pd.DataFrame()
    combined.to_csv(run_dir / "packet_flow_all.csv", index=False)
    fig = make_metric_grid(summary, settings["capacity_mbps"])
    fig.write_html(run_dir / "comparison.html", include_plotlyjs=True, full_html=True)
    manifest = {
        **settings,
        "traffic_levels": summary[["scenario", "traffic_intensity"]].drop_duplicates().to_dict("records"),
        "algorithms": list(ALGORITHMS),
        "traffic_profile": vars(SimulationConfig().traffic),
        "outputs": ["comparison.csv", "traffic_class_summary.csv", "comparison.html", "packet_flow_all.csv"],
    }
    (run_dir / "configuration.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return run_dir, combined


def performance_charts(summary: pd.DataFrame, capacity_mbps: float):
    """Build directly comparable scenario-by-scheduler metric charts."""
    fig = make_metric_grid(summary, capacity_mbps)
    st.plotly_chart(fig, use_container_width=True)


def make_metric_grid(summary: pd.DataFrame, capacity_mbps: float):
    from plotly.subplots import make_subplots

    metrics = [
        ("throughput_mbps", "Delivered throughput (Mbps)"),
        ("average_delay_ms", "Mean packet delay (ms)"),
        ("packet_loss_percent", "Packet loss (%)"),
        ("jain_fairness", "Subscriber fairness (Jain index)"),
    ]
    levels = summary["scenario"].drop_duplicates().tolist()
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[title for _, title in metrics],
        horizontal_spacing=0.12, vertical_spacing=0.22,
    )
    for column, (metric, title) in enumerate(metrics):
        row, col = divmod(column, 2)
        for algorithm in ALGORITHMS:
            data = summary[summary["algorithm"] == algorithm]
            fig.add_trace(
                go.Bar(
                    x=data["scenario"], y=data[metric], name=algorithm,
                    legendgroup=algorithm, showlegend=column == 0,
                    marker_color=ALGORITHM_COLORS[algorithm],
                    text=data[metric].map(lambda value: f"{value:.2f}"),
                    textposition="outside", cliponaxis=False,
                    hovertemplate=f"{algorithm}<br>%{{x}}<br>{title}: %{{y:.3f}}<extra></extra>",
                ), row=row + 1, col=col + 1,
            )
        fig.update_xaxes(title_text="Traffic level", categoryorder="array", categoryarray=levels,
                         row=row + 1, col=col + 1)
        fig.update_yaxes(title_text=title, rangemode="tozero", row=row + 1, col=col + 1)
        if metric == "throughput_mbps":
            fig.add_hline(y=capacity_mbps, line_dash="dash", line_color="#334155",
                          annotation_text=f"Capacity {capacity_mbps:g} Mbps",
                          row=row + 1, col=col + 1)
    fig.update_layout(
        barmode="group", height=760, template="plotly_white",
        margin={"t": 90, "b": 25, "l": 45, "r": 30},
        legend={"orientation": "h", "y": 1.08, "x": 0},
        font={"size": 12},
    )
    return fig


def packet_animation(packet_id: int, flows: dict[str, pd.DataFrame]):
    """Plotly animation of a recorded packet across scheduler lanes."""
    algorithms = list(flows)
    packets = [flows[name].loc[lambda frame: frame.packet_id == packet_id].iloc[0]
               for name in algorithms]
    ys = list(range(len(algorithms), 0, -1))
    fig = go.Figure()
    for y in ys:
        fig.add_trace(go.Scatter(x=[0.14, 0.82], y=[y, y], mode="lines",
            line={"color": "#cbd5e1", "width": 3}, hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=[0.14] * len(ys), y=ys, mode="markers+text",
        text=[f"SS-{int(packet.subscriber_id):02d}" for packet in packets],
        textposition="bottom center", marker={"size": 18, "color": "#e2e8f0",
        "line": {"color": "#475569", "width": 1}}, name="Subscriber station", hoverinfo="text"))
    fig.add_trace(go.Scatter(x=[0.82] * len(ys), y=ys, mode="markers+text",
        text=["BASE STATION"] * len(ys), textposition="top center",
        marker={"size": 19, "symbol": "diamond", "color": "#0f172a"},
        name="Base station", hoverinfo="text"))
    status = []
    destinations = []
    traffic = str(packets[0].traffic_type)
    for packet in packets:
        sent = packet.outcome == "Transmitted"
        status.append(packet.outcome)
        destinations.append(0.80 if sent else (0.34 if packet.outcome == "Overflow drop" else 0.24))
    fig.add_trace(go.Scatter(x=[0.97] * len(ys), y=ys, mode="text", text=status,
        textposition="middle right", textfont={"size": 11, "color": "#334155"},
        hoverinfo="skip", showlegend=False))
    for algorithm, packet, y in zip(algorithms, packets, ys):
        sent = packet.outcome == "Transmitted"
        fig.add_trace(go.Scatter(
            x=[0.14], y=[y], mode="markers", name=algorithm,
            marker={"size": 17, "color": TRAFFIC_COLORS.get(traffic, "#64748b"),
                    "symbol": "circle" if sent else ("x" if packet.outcome == "Overflow drop" else "circle-open"),
                    "line": {"width": 2, "color": ALGORITHM_COLORS[algorithm]}},
            hovertemplate=(f"{algorithm}<br>packet #{packet_id}<br>{traffic.title()} {int(packet.size_bytes)} B"
                f"<br>{packet.outcome}<br>arrival={packet.arrival_time_s:.4f}s"
                f"<br>transmit={packet.transmit_time_s if sent else 'not sent'}<extra></extra>"),
            showlegend=False,
        ))
    marker_trace_ids = list(range(len(fig.data) - len(ys), len(fig.data)))
    frames = []
    for step in range(13):
        fraction = step / 12
        positions = [0.14 + (destination - 0.14) * fraction for destination in destinations]
        frames.append(go.Frame(name=str(step), traces=marker_trace_ids,
            data=[go.Scatter(x=[x], y=[y]) for x, y in zip(positions, ys)]))
    fig.frames = frames
    fig.update_layout(
        title=f"Packet #{packet_id:,}: {traffic.title()} / {int(packets[0].size_bytes):,} bytes",
        height=430, template="plotly_white", showlegend=False,
        margin={"l": 20, "r": 130, "t": 60, "b": 90},
        xaxis={"range": [-0.1, 1.35], "visible": False},
        yaxis={"range": [0.4, len(ys) + 0.6], "visible": False},
        updatemenus=[{"type": "buttons", "direction": "left", "x": 0.02, "y": -0.20,
            "buttons": [
                {"label": "Play", "method": "animate", "args": [None, {"frame": {"duration": 100, "redraw": True}, "fromcurrent": True}]},
                {"label": "Pause", "method": "animate", "args": [[None], {"mode": "immediate", "frame": {"duration": 0, "redraw": False}}]},
            ]}],
        sliders=[{"active": 0, "x": 0.30, "y": -0.20, "len": 0.67, "steps": [
            {"label": str(step), "method": "animate", "args": [[str(step)], {"mode": "immediate", "frame": {"duration": 0, "redraw": True}, "transition": {"duration": 0}}]}
            for step in range(13)
        ]}],
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown(
    """<style>
    .block-container {max-width:1380px;padding-top:1.5rem;padding-bottom:2rem}
    [data-testid="stMetric"] {background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px}
    </style>""",
    unsafe_allow_html=True,
)
st.title("WiMAX MAC Simulation")
st.caption("Set traffic intensity levels, compare four schedulers, and replay a real packet through each one.")

with st.expander("Advanced settings", expanded=False):
    c1, c2, c3, c4 = st.columns(4)
    subscribers = c1.number_input("Subscriber stations", 1, 50, 10)
    duration_s = c2.number_input("Duration (seconds)", 0.2, 30.0, 2.0, step=0.2)
    capacity_mbps = c3.number_input("Link capacity (Mbps)", 0.1, 100.0, 10.0, step=0.5)
    queue_limit = c4.number_input("Queue per subscriber (packets)", 1, 2000, 210, step=10)
    st.caption("Voice, video, and data packet rates and sizes use the project defaults. Queue capacity is shared across all three traffic classes for each subscriber.")
    seed = st.number_input("Random seed", 0, 2_147_483_647, 2026)

st.header("Traffic levels")
st.caption("Intensity scales packet arrival rates. Add rows to try your own loads; all four schedulers use the same arrival trace within each level.")
if "traffic_levels" not in st.session_state:
    st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
levels = st.data_editor(
    st.session_state.traffic_levels,
    num_rows="dynamic", hide_index=True, use_container_width=True,
    column_config={
        "Traffic level": st.column_config.TextColumn(required=True),
        "Intensity": st.column_config.NumberColumn(min_value=0.01, max_value=10.0, step=0.05, format="%.2f", required=True),
        "Run": st.column_config.CheckboxColumn(default=True),
    },
    key="traffic_level_editor",
)
st.session_state.traffic_levels = levels

run_clicked = st.button("Run comparison", type="primary", use_container_width=True)
if run_clicked:
    selected = levels.copy()
    selected["Traffic level"] = selected["Traffic level"].fillna("").astype(str).str.strip()
    selected["Intensity"] = pd.to_numeric(selected["Intensity"], errors="coerce")
    selected = selected[
        selected["Run"].fillna(False)
        & selected["Traffic level"].ne("")
        & selected["Intensity"].notna()
        & selected["Intensity"].gt(0)
    ]
    if selected.empty:
        st.error("Add or enable a traffic level with an intensity above zero.")
    elif len(selected) > 8:
        st.error("Run up to 8 traffic levels at a time.")
    elif selected["Traffic level"].duplicated().any():
        st.error("Give each traffic level a different name.")
    else:
        settings = {
            "subscribers": int(subscribers), "duration_s": float(duration_s),
            "capacity_mbps": float(capacity_mbps), "queue_limit": int(queue_limit), "seed": int(seed),
        }
        with st.spinner("Simulating packet traffic..."):
            summary, class_summary, flows = simulate_levels(selected.to_dict("records"), settings)
            artifact_dir, combined_flow = save_run_artifacts(summary, class_summary, flows, settings)
        st.session_state.simulation_run = {
            "summary": summary, "class_summary": class_summary,
            "flows": flows, "settings": settings,
            "artifact_dir": str(artifact_dir.resolve()), "combined_flow": combined_flow,
        }

if "simulation_run" not in st.session_state:
    st.info("Edit the traffic levels, then select **Run comparison**. The default run compares low, moderate, and high load.")
    st.stop()

run = st.session_state.simulation_run
summary, class_summary, flows, settings = (
    run["summary"], run["class_summary"], run["flows"], run["settings"]
)
st.success(f"Run outputs saved to: {run['artifact_dir']}")
output_col, flow_col = st.columns(2)
with output_col:
    st.download_button("Download interactive comparison graph (HTML)",
        (Path(run["artifact_dir"]) / "comparison.html").read_bytes(),
        "comparison.html", "text/html")
with flow_col:
    st.download_button("Download full packet-flow data (CSV)",
        run["combined_flow"].to_csv(index=False), "packet_flow_all.csv", "text/csv")

st.header("Scheduler comparison")
st.caption("Bars share a scale within each metric. The throughput capacity line marks the maximum link rate. Loss is queue overflow; end-of-run backlog is counted separately.")
performance_charts(summary, settings["capacity_mbps"])

table = summary[[
    "scenario", "algorithm", "generated_packets", "delivered_packets", "delivered_bytes",
    "dropped_packets", "queued_at_end", "offered_load_mbps", "throughput_mbps",
    "average_delay_ms", "p95_delay_ms", "packet_loss_percent", "jain_fairness",
]].rename(columns={
    "scenario": "Traffic level", "algorithm": "Scheduler", "generated_packets": "Generated",
    "delivered_packets": "Sent packets", "delivered_bytes": "Sent bytes",
    "dropped_packets": "Dropped", "queued_at_end": "Backlog",
    "offered_load_mbps": "Actual offered Mbps", "throughput_mbps": "Throughput Mbps",
    "average_delay_ms": "Mean delay ms", "p95_delay_ms": "P95 delay ms",
    "packet_loss_percent": "Loss %", "jain_fairness": "Fairness",
})
st.dataframe(
    table, hide_index=True, use_container_width=True,
    column_config={
        "Actual offered Mbps": st.column_config.NumberColumn(format="%.3f"),
        "Throughput Mbps": st.column_config.NumberColumn(format="%.3f"),
        "Mean delay ms": st.column_config.NumberColumn(format="%.2f"),
        "P95 delay ms": st.column_config.NumberColumn(format="%.2f"),
        "Loss %": st.column_config.NumberColumn(format="%.2f"),
        "Fairness": st.column_config.NumberColumn(format="%.3f"),
    },
)
st.download_button("Download comparison table (CSV)", table.to_csv(index=False), "scheduler_comparison.csv", "text/csv")

st.header("Voice, video, and data")
class_scenario = st.selectbox("Traffic level for class analysis",
    summary["scenario"].drop_duplicates().tolist(), key="class_analysis_scenario")
class_view = class_summary[class_summary.scenario == class_scenario]
class_figure = px.bar(
    class_view, x="traffic_type", y="throughput_mbps", color="algorithm", barmode="group",
    color_discrete_map=ALGORITHM_COLORS,
    labels={"traffic_type": "Traffic class", "throughput_mbps": "Delivered throughput (Mbps)", "algorithm": "Scheduler"},
    title=f"Delivered voice, video, and data traffic - {class_scenario}",
)
st.plotly_chart(class_figure, use_container_width=True)
class_table = class_view[[
    "algorithm", "traffic_type", "generated_packets", "generated_bytes", "transmitted_packets",
    "transmitted_bytes", "dropped_packets", "remaining_packets", "throughput_mbps", "average_delay_ms",
]].rename(columns={
    "algorithm": "Scheduler", "traffic_type": "Class", "generated_packets": "Generated packets",
    "generated_bytes": "Generated bytes", "transmitted_packets": "Sent packets",
    "transmitted_bytes": "Sent bytes", "dropped_packets": "Dropped", "remaining_packets": "Backlog",
    "throughput_mbps": "Throughput Mbps", "average_delay_ms": "Mean delay ms",
})
st.dataframe(class_table, hide_index=True, use_container_width=True)

st.header("Packet flow replay")
scenario = st.selectbox("Traffic level", summary["scenario"].drop_duplicates().tolist(), key="replay_scenario")
reference = flows[(scenario, "FIFO")]
if reference.empty:
    st.info("No packets were generated for this traffic level. Increase its intensity or duration.")
else:
    packet_index = st.slider("Choose packet from shared arrival trace", 0, len(reference) - 1, 0)
    packet_id = int(reference.iloc[packet_index]["packet_id"])
    selected_packet = reference.iloc[packet_index]
    st.caption(
        f"Packet #{packet_id:,} · SS-{int(selected_packet.subscriber_id):02d} · "
        f"{selected_packet.traffic_type.title()} · {int(selected_packet.size_bytes):,} bytes · "
        f"arrived at {selected_packet.arrival_time_s:.3f} s"
    )
    packet_animation(packet_id, {name: flows[(scenario, name)] for name in ALGORITHMS})
    outcomes = []
    for name in ALGORITHMS:
        packet = flows[(scenario, name)].loc[lambda frame: frame.packet_id == packet_id].iloc[0]
        outcomes.append({
            "Scheduler": name, "Outcome": packet.outcome,
            "Sent at (s)": packet.transmit_time_s,
            "Delay (ms)": packet.delay_ms,
            "SS queue after arrival": packet.subscriber_queue_after_arrival,
            "Frame": packet.frame,
            "Decision": packet.scheduler_decision or packet.drop_reason or "Still queued at end",
        })
    st.dataframe(pd.DataFrame(outcomes), hide_index=True, use_container_width=True)
    st.caption("The animation compares this exact generated packet across schedulers. A packet moves to the base station when transmitted, fades on overflow drop, or stays near its subscriber if still queued.")

    all_flow = pd.concat(
        [flows[(scenario, name)].assign(scenario=scenario, scheduler=name) for name in ALGORITHMS],
        ignore_index=True,
    )
    flow_download = all_flow.to_csv(index=False)
    st.download_button("Download packet flow for all schedulers (CSV)", flow_download, f"{scenario.lower().replace(' ', '_')}_packet_flow.csv", "text/csv")

st.caption("This is an educational WiMAX-inspired MAC simulation. It models packet queues and frame scheduling, not the physical radio layer.")
