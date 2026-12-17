"""Interactive Streamlit dashboard for WiMAX-inspired MAC scheduling and packet flow."""
from __future__ import annotations

import html as _html
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from config import SimulationConfig
from wimax_mac.animation_component import (
    render_comparison_animation,
    render_single_packet_animation,
)
from wimax_mac.flow_inspector import (
    SCHEDULER_ACCENTS,
    TRAFFIC_META,
    build_comparison_payload,
    build_packet_flow_df,
    build_single_packet_payload,
    extract_packet_journeys,
    format_terminal_scenario_summary,
)
from wimax_mac.schedulers import (
    FCFSScheduler,
    PriorityScheduler,
    RoundRobinScheduler,
    WeightedPriorityScheduler,
)
from wimax_mac.simulation import generate_trace, run_simulation


st.set_page_config(
    page_title="WiMAX MAC Lab · Packet Flow Monitor",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ALGORITHMS = {
    "FCFS": FCFSScheduler,
    "Round Robin": RoundRobinScheduler,
    "Strict Priority": PriorityScheduler,
    "Weighted Priority": WeightedPriorityScheduler,
}

ALGORITHM_COLORS = {
    "FCFS": "#38bdf8",
    "Round Robin": "#f59e0b",
    "Strict Priority": "#10b981",
    "Weighted Priority": "#a855f7",
}

DEFAULT_LEVELS = pd.DataFrame(
    [
        {"Traffic level": "Low load", "Subscribers": 5, "Intensity": 0.50, "Run": True},
        {"Traffic level": "Moderate load", "Subscribers": 10, "Intensity": 1.00, "Run": True},
        {"Traffic level": "High load", "Subscribers": 20, "Intensity": 1.50, "Run": True},
    ]
)

DEFAULT_SETTINGS = {
    "subscribers": 10,
    "duration_s": 3.0,
    "capacity_mbps": 10.0,
    "queue_limit": 210,
    "seed": 2026,
}


def inject_dashboard_css() -> None:
    """Apply modern dark navy/blue styling, rounded cards, and clean typography."""
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at 18% 0%, rgba(14, 116, 144, 0.14), transparent 42%),
                        radial-gradient(circle at 88% 8%, rgba(37, 99, 235, 0.12), transparent 40%),
                        #070d1a;
            color: #f1f5f9;
        }
        .block-container {
            max-width: 1420px;
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
        }
        .hero-header {
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.94), rgba(17, 30, 56, 0.92));
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 14px;
            box-shadow: 0 12px 30px rgba(2, 6, 23, 0.45);
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
        }
        .hero-title {
            font-size: 1.55rem;
            font-weight: 800;
            letter-spacing: -0.01em;
            color: #f8fafc;
            margin: 0;
        }
        .hero-sub {
            font-size: 0.9rem;
            color: #94a3b8;
            margin-top: 4px;
        }
        .scope-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            color: #7dd3fc;
            background: rgba(14, 116, 144, 0.22);
            border: 1px solid rgba(56, 189, 248, 0.35);
        }
        .section-banner {
            margin-top: 1.2rem;
            margin-bottom: 0.65rem;
            padding-bottom: 0.45rem;
            border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        }
        .section-banner h2 {
            font-size: 1.18rem;
            font-weight: 700;
            color: #f8fafc;
            margin: 0;
        }
        .section-banner p {
            font-size: 0.85rem;
            color: #94a3b8;
            margin: 3px 0 0 0;
        }
        [data-testid="stMetric"] {
            background: linear-gradient(180deg, #0f172a 0%, #0b1324 100%);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 12px;
            padding: 12px 14px;
            box-shadow: 0 6px 18px rgba(2, 6, 23, 0.35);
        }
        [data-testid="stMetricLabel"] {
            color: #94a3b8 !important;
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        [data-testid="stMetricValue"] {
            color: #f8fafc !important;
            font-size: 1.35rem !important;
            font-weight: 700 !important;
        }
        .class-card {
            background: linear-gradient(180deg, #0f172a 0%, #0b1324 100%);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 8px 20px rgba(2, 6, 23, 0.35);
        }
        .class-card-hdr {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            font-weight: 700;
            font-size: 0.96rem;
        }
        .class-stat-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
        }
        .class-stat {
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.1);
            border-radius: 8px;
            padding: 7px 9px;
        }
        .class-stat-lbl {
            font-size: 0.7rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .class-stat-val {
            font-size: 0.92rem;
            font-weight: 700;
            color: #f8fafc;
            margin-top: 2px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_live_console_html(
    active_scenario: str,
    active_idx: int,
    total_scenarios: int,
    status_line: str,
    progress_pct: float,
    lanes_anim: list[dict] | None,
    completed_cards: list[str],
    packet_banner: str = "",
) -> str:
    """Build sleek dark-navy 4-scheduler side-by-side live simulation & packet animation HTML."""
    lanes_html = ""
    if lanes_anim:
        lane_rows = []
        for ln in lanes_anim:
            pct = ln["pct"]
            col = ln["color"]
            alg_col = ln["alg_color"]
            alg = _html.escape(ln["algorithm"])
            badge = _html.escape(ln["badge"])
            pkt_info = _html.escape(ln["pkt_info"])
            metrics_line = _html.escape(ln["metrics_line"])
            lane_rows.append(
                f'<div style="background:#081020;border:1px solid rgba(148,163,184,0.18);border-left:4px solid {alg_col};border-radius:10px;padding:8px 11px;margin-bottom:7px;">'
                f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px;">'
                f'<span style="color:#f8fafc;font-weight:700;font-size:12.5px;">{alg} <span style="color:#94a3b8;font-weight:500;font-size:11px;">· {pkt_info}</span></span>'
                f'<span style="color:{col};font-weight:700;font-size:11.5px;">{badge}</span>'
                f'</div>'
                f'<div style="display:grid;grid-template-columns:1.35fr 1.65fr;gap:12px;align-items:center;">'
                f'<div>'
                f'<div style="display:flex;justify-content:space-between;font-size:10px;color:#64748b;margin-bottom:2px;"><span>SS Queue</span><span>Scheduler</span><span>BS / Result</span></div>'
                f'<div style="position:relative;height:12px;border-radius:999px;background:#111d35;border:1px solid rgba(148,163,184,0.2);overflow:hidden;">'
                f'<div style="height:100%;width:{pct:.1f}%;background:linear-gradient(90deg, rgba(56,189,248,0.22), {col});border-radius:999px;"></div>'
                f'<div style="position:absolute;top:1px;left:calc({pct:.1f}% - 5px);width:10px;height:10px;border-radius:50%;background:{col};box-shadow:0 0 8px {col};border:1.5px solid #ffffff;"></div>'
                f'</div>'
                f'</div>'
                f'<div style="font-size:11.5px;color:#cbd5e1;text-align:right;font-variant-numeric:tabular-nums;">{metrics_line}</div>'
                f'</div>'
                f'</div>'
            )
        banner_html = (
            f'<div style="font-size:11.5px;color:#7dd3fc;font-weight:600;margin-bottom:7px;">{_html.escape(packet_banner)}</div>'
            if packet_banner
            else ""
        )
        lanes_html = f'<div style="margin-top:10px;">{banner_html}{"".join(lane_rows)}</div>'

    cards_html = "".join(completed_cards)
    grid_html = (
        f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;margin-top:10px;">{cards_html}</div>'
        if cards_html
        else ""
    )
    return (
        f'<div style="background:linear-gradient(180deg,#0d172d 0%,#081020 100%);border:1px solid rgba(56,189,248,0.35);border-radius:14px;padding:14px 16px;margin-bottom:12px;box-shadow:0 12px 28px rgba(2,6,23,0.5);font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">'
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;">'
        f'<div style="display:flex;align-items:center;gap:8px;">'
        f'<span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#38bdf8;box-shadow:0 0 8px #38bdf8;"></span>'
        f'<span style="font-size:13px;font-weight:700;color:#f8fafc;letter-spacing:0.04em;">LIVE 4-SCHEDULER SIDE-BY-SIDE FLOW &amp; OUTPUTS</span>'
        f'</div>'
        f'<span style="font-size:12px;font-weight:600;color:#7dd3fc;background:rgba(14,116,144,0.22);border:1px solid rgba(56,189,248,0.35);padding:2px 10px;border-radius:999px;">'
        f'Scenario {active_idx}/{total_scenarios} · {_html.escape(active_scenario)} ({progress_pct:.0f}%)'
        f'</span>'
        f'</div>'
        f'<div style="margin-top:8px;font-size:12.5px;color:#cbd5e1;">{_html.escape(status_line)}</div>'
        f'<div style="margin-top:6px;height:6px;border-radius:999px;background:#1e293b;overflow:hidden;">'
        f'<div style="height:100%;width:{progress_pct:.1f}%;background:linear-gradient(90deg,#0284c7,#10b981);"></div>'
        f'</div>'
        f'{lanes_html}'
        f'{grid_html}'
        f'</div>'
    )


def simulate_levels(levels, settings, show_progress: bool = True, live_slot=None, animate_replay: bool = False):
    """Run all four schedulers across each enabled traffic level using shared traces."""
    rows, class_rows, bundles, journeys = [], [], {}, {}
    total_runs = len(levels) * len(ALGORITHMS)
    progress = st.progress(0, text="Running the selected traffic levels...") if (show_progress and live_slot is None) else None
    completed = 0
    completed_cards: list[str] = []

    for s_idx, level in enumerate(levels, start=1):
        scenario = str(level["Traffic level"]).strip()
        intensity = float(level["Intensity"])
        raw_subs = level.get("Subscribers")
        num_subs = int(raw_subs) if pd.notna(raw_subs) and int(raw_subs) > 0 else int(settings["subscribers"])
        config = SimulationConfig(
            num_subscribers=num_subs,
            duration_s=settings["duration_s"],
            link_rate_bps=settings["capacity_mbps"] * 1_000_000,
            queue_limit_packets_per_ss=settings["queue_limit"],
            seed=settings["seed"],
            traffic_intensity=intensity,
        )
        expected_mbps = config.expected_offered_mbps_per_subscriber * num_subs
        if live_slot is not None and animate_replay:
            live_slot.html(
                _render_live_console_html(
                    scenario,
                    s_idx,
                    len(levels),
                    f"Generating shared arrival trace & evaluating all 4 schedulers: {num_subs} subscribers, {intensity:.2f}x intensity, expected load {expected_mbps:.3f} Mbps...",
                    (completed / max(1, total_runs)) * 100.0,
                    None,
                    completed_cards,
                )
            )

        trace = generate_trace(config)
        scen_rows = []
        for name, factory in ALGORITHMS.items():
            scheduler = factory(config.weighted_priorities) if name == "Weighted Priority" else factory()
            result, station = run_simulation(config, scheduler, trace)
            summary = {key: value for key, value in result.items() if not isinstance(value, (dict, list))}
            summary.update(scenario=scenario, traffic_intensity=intensity)
            rows.append(summary)
            scen_rows.append(summary)
            for traffic in result["per_traffic_class"]:
                class_rows.append({**traffic, "scenario": scenario, "algorithm": name})
            bundles[(scenario, name)] = build_packet_flow_df(station)
            journeys[(scenario, name)] = extract_packet_journeys(station, config, trace)
            completed += 1
            if progress is not None:
                progress.progress(completed / total_runs, text=f"{scenario}: {name} ({completed}/{total_runs})")

        # Build clean completed card showing all 4 schedulers for this scenario
        sched_lines = []
        for r in scen_rows:
            alg_c = ALGORITHM_COLORS[r["algorithm"]]
            sched_lines.append(
                f'<div style="display:flex;justify-content:space-between;font-size:11px;padding:2px 0;border-bottom:1px solid rgba(148,163,184,0.08);">'
                f'<span style="color:{alg_c};font-weight:700;">{_html.escape(r["algorithm"])}</span>'
                f'<span style="color:#e2e8f0;font-variant-numeric:tabular-nums;">{r["throughput_mbps"]:.3f} Mbps · {r["average_delay_ms"]:.1f} ms · {r["packet_loss_percent"]:.2f}% loss</span>'
                f'</div>'
            )
        completed_cards.append(
            f'<div style="background:#0f172a;border:1px solid rgba(16,185,129,0.35);border-radius:10px;padding:9px 11px;">'
            f'<div style="display:flex;justify-content:space-between;font-size:12px;font-weight:700;color:#6ee7b7;margin-bottom:5px;">'
            f'<span>✓ {_html.escape(scenario)} ({num_subs} SS · {intensity:.2f}x)</span>'
            f'<span style="color:#94a3b8;font-weight:600;">{expected_mbps:.2f} Mbps offered</span>'
            f'</div>'
            f'{"".join(sched_lines)}'
            f'</div>'
        )

        # Animate ALL 4 schedulers side-by-side on a shared packet from this scenario
        if live_slot is not None and animate_replay and trace:
            # Prefer a packet with differing outcomes/delays across the 4 schedulers if available
            ref_df = bundles[(scenario, "FCFS")]
            sample_pid = int(ref_df.iloc[min(len(ref_df) - 1, max(0, len(ref_df) // 3))]["packet_id"])
            outcome_df = pd.DataFrame(
                {alg: bundles[(scenario, alg)].set_index("packet_id")["outcome"] for alg in ALGORITHMS}
            )
            diff_pids = outcome_df[outcome_df.nunique(axis=1) > 1].index.tolist()
            if diff_pids:
                sample_pid = int(diff_pids[len(diff_pids) // 2])

            sample_j_ref = journeys[(scenario, "FCFS")][sample_pid]
            pkt_banner = (
                f"Side-by-Side Trace Replay — Packet #{sample_pid:,} · "
                f"{sample_j_ref['subscriber_label']} · {sample_j_ref['traffic_label']} ({sample_j_ref['size_bytes']:,} B) · "
                f"Arrived {sample_j_ref['arrival_time_s']:.4f} s"
            )
            scen_row_map = {r["algorithm"]: r for r in scen_rows}
            steps = 10
            for step_i in range(steps + 1):
                frac = step_i / steps
                lanes_anim = []
                for alg_name in ALGORITHMS:
                    j = journeys[(scenario, alg_name)][sample_pid]
                    sr = scen_row_map[alg_name]
                    outcome = j["outcome"]
                    max_pct = 96.0 if outcome == "Transmitted" else (42.0 if outcome == "Overflow drop" else 56.0)
                    cur_pct = 5.0 + (max_pct - 5.0) * frac
                    if outcome == "Transmitted":
                        badge = f"Transmitted (Frame #{j['frame']}, {j['delay_ms']:.2f} ms)" if step_i == steps else "Scheduling -> Frame TX"
                        col = "#10b981" if step_i == steps else TRAFFIC_META[j["traffic_type"]]["color"]
                    elif outcome == "Overflow drop":
                        badge = "Overflow Drop (Queue Full)" if step_i == steps else "Checking SS Queue..."
                        col = "#ef4444" if step_i == steps else TRAFFIC_META[j["traffic_type"]]["color"]
                    else:
                        badge = f"Backlog at End (Pos #{j['backlog_position']})" if step_i == steps else "Queued in SS Buffer"
                        col = "#f59e0b" if step_i == steps else TRAFFIC_META[j["traffic_type"]]["color"]

                    lanes_anim.append(
                        {
                            "algorithm": alg_name,
                            "alg_color": ALGORITHM_COLORS[alg_name],
                            "pct": cur_pct,
                            "color": col,
                            "badge": badge,
                            "pkt_info": f"{j['traffic_label']} #{sample_pid:,}",
                            "metrics_line": (
                                f"TP: {sr['throughput_mbps']:.3f} Mbps · "
                                f"Bytes: {int(sr['delivered_bytes']):,} · "
                                f"Delay: {sr['average_delay_ms']:.2f} ms · "
                                f"Loss: {sr['packet_loss_percent']:.2f}% · "
                                f"Fair: {sr['jain_fairness']:.3f}"
                            ),
                        }
                    )

                live_slot.html(
                    _render_live_console_html(
                        scenario,
                        s_idx,
                        len(levels),
                        f"{scenario}: subscribers={num_subs}, intensity={intensity:.2f}, expected load={expected_mbps:.3f} Mbps",
                        (completed / max(1, total_runs)) * 100.0,
                        lanes_anim,
                        completed_cards,
                        packet_banner=pkt_banner,
                    )
                )
                time.sleep(0.14)
            time.sleep(0.55)

    if live_slot is not None and animate_replay and completed_cards:
        live_slot.html(
            _render_live_console_html(
                "All Scenarios Complete",
                len(levels),
                len(levels),
                "Completed all scenarios across FCFS, Round Robin, Strict Priority, and Weighted Priority. Inspect the live 4-scheduler comparison and percentage breakdown below.",
                100.0,
                lanes_anim if levels and trace else None,
                completed_cards,
                packet_banner=pkt_banner if levels and trace else "",
            )
        )

    if progress is not None:
        progress.empty()
    return pd.DataFrame(rows), pd.DataFrame(class_rows), bundles, journeys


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
        "traffic_levels": summary[["scenario", "subscribers", "traffic_intensity"]].drop_duplicates().to_dict("records"),
        "algorithms": list(ALGORITHMS),
        "traffic_profile": vars(SimulationConfig().traffic),
        "outputs": ["comparison.csv", "traffic_class_summary.csv", "comparison.html", "packet_flow_all.csv"],
    }
    (run_dir / "configuration.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return run_dir, combined


def make_metric_grid(summary: pd.DataFrame, capacity_mbps: float):
    """Build dark-themed scenario-by-scheduler metric charts."""
    metrics = [
        ("throughput_mbps", "Delivered throughput (Mbps)"),
        ("average_delay_ms", "Mean packet delay (ms)"),
        ("packet_loss_percent", "Packet loss (%)"),
        ("jain_fairness", "Subscriber fairness (Jain index)"),
    ]
    levels = summary["scenario"].drop_duplicates().tolist()
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=[title for _, title in metrics],
        horizontal_spacing=0.11,
        vertical_spacing=0.22,
    )
    for column, (metric, title) in enumerate(metrics):
        row, col = divmod(column, 2)
        for algorithm in ALGORITHMS:
            data = summary[summary["algorithm"] == algorithm]
            fig.add_trace(
                go.Bar(
                    x=data["scenario"],
                    y=data[metric],
                    name=algorithm,
                    legendgroup=algorithm,
                    showlegend=column == 0,
                    marker_color=ALGORITHM_COLORS[algorithm],
                    text=data[metric].map(lambda value: f"{value:.2f}"),
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=f"{algorithm}<br>%{{x}}<br>{title}: %{{y:.3f}}<extra></extra>",
                ),
                row=row + 1,
                col=col + 1,
            )
        fig.update_xaxes(
            title_text="Traffic level",
            categoryorder="array",
            categoryarray=levels,
            gridcolor="rgba(148,163,184,0.1)",
            row=row + 1,
            col=col + 1,
        )
        fig.update_yaxes(
            title_text=title,
            rangemode="tozero",
            gridcolor="rgba(148,163,184,0.12)",
            row=row + 1,
            col=col + 1,
        )
        if metric == "throughput_mbps":
            fig.add_hline(
                y=capacity_mbps,
                line_dash="dash",
                line_color="#94a3b8",
                annotation_text=f"Capacity {capacity_mbps:g} Mbps",
                annotation_font_color="#cbd5e1",
                row=row + 1,
                col=col + 1,
            )
    fig.update_layout(
        barmode="group",
        height=740,
        template="plotly_dark",
        paper_bgcolor="#0c162b",
        plot_bgcolor="#081020",
        margin={"t": 90, "b": 30, "l": 50, "r": 30},
        legend={"orientation": "h", "y": 1.08, "x": 0},
        font={"size": 12, "color": "#e2e8f0"},
    )
    return fig


def execute_simulation_run(
    levels_df: pd.DataFrame,
    settings: dict,
    show_progress: bool = True,
    live_slot=None,
    animate_replay: bool = False,
) -> None:
    """Run simulation levels, save artifacts, and store everything in session state."""
    summary, class_summary, flows, journeys = simulate_levels(
        levels_df.to_dict("records"),
        settings,
        show_progress=show_progress,
        live_slot=live_slot,
        animate_replay=animate_replay,
    )
    artifact_dir, combined_flow = save_run_artifacts(summary, class_summary, flows, settings)
    st.session_state.simulation_run = {
        "summary": summary,
        "class_summary": class_summary,
        "flows": flows,
        "journeys": journeys,
        "settings": settings,
        "artifact_dir": str(artifact_dir.resolve()),
        "combined_flow": combined_flow,
    }


def render_performance_summary(summary: pd.DataFrame, class_summary: pd.DataFrame, scenario: str, scheduler: str) -> None:
    """Render compact KPI cards and Voice/Video/Data class statistics below the animation."""
    st.markdown(
        '<div class="section-banner"><h2>Performance Summary</h2>'
        '<p>Measured MAC-level KPIs and traffic-class breakdown for the active scenario and scheduler.</p></div>',
        unsafe_allow_html=True,
    )

    scen_list = summary["scenario"].drop_duplicates().tolist()
    sched_list = list(ALGORITHMS.keys())
    c_scen, c_sched = st.columns([1, 1])
    sum_scen = c_scen.selectbox(
        "Summary scenario",
        scen_list,
        index=scen_list.index(scenario) if scenario in scen_list else 0,
        key="summary_scenario_select",
    )
    sum_sched = c_sched.selectbox(
        "Summary scheduler",
        sched_list,
        index=sched_list.index(scheduler) if scheduler in sched_list else 0,
        key="summary_scheduler_select",
    )

    row = summary[(summary["scenario"] == sum_scen) & (summary["algorithm"] == sum_sched)].iloc[0]

    r1 = st.columns(4)
    r1[0].metric("Generated Packets", f"{int(row['generated_packets']):,}")
    r1[1].metric("Transmitted Packets", f"{int(row['delivered_packets']):,}")
    r1[2].metric("Dropped Packets (Overflow)", f"{int(row['dropped_packets']):,}")
    r1[3].metric("Remaining Backlog", f"{int(row['queued_at_end']):,}")

    r2 = st.columns(4)
    r2[0].metric("Average Packet Delay", f"{float(row['average_delay_ms']):.2f} ms")
    r2[1].metric("Delivered Throughput", f"{float(row['throughput_mbps']):.3f} Mbps")
    r2[2].metric("Packet Loss", f"{float(row['packet_loss_percent']):.2f}%")
    r2[3].metric("Jain's Fairness Index", f"{float(row['jain_fairness']):.3f}")

    class_rows = class_summary[
        (class_summary["scenario"] == sum_scen) & (class_summary["algorithm"] == sum_sched)
    ]
    cols = st.columns(3)
    for idx, kind in enumerate(("voice", "video", "data")):
        meta = TRAFFIC_META[kind]
        c_row = class_rows[class_rows["traffic_type"] == kind].iloc[0]
        with cols[idx]:
            st.html(
                f'<div class="class-card" style="border-top: 3px solid {meta["color"]};">'
                f'<div class="class-card-hdr">'
                f'<span style="color:#f8fafc;">● {meta["label"]} Traffic</span>'
                f'<span style="color:{meta["color"]};font-size:0.82rem;">{float(c_row["throughput_mbps"]):.3f} Mbps</span>'
                f'</div>'
                f'<div class="class-stat-grid">'
                f'<div class="class-stat"><div class="class-stat-lbl">Generated</div><div class="class-stat-val">{int(c_row["generated_packets"]):,}</div></div>'
                f'<div class="class-stat"><div class="class-stat-lbl">Transmitted</div><div class="class-stat-val" style="color:#34d399;">{int(c_row["transmitted_packets"]):,}</div></div>'
                f'<div class="class-stat"><div class="class-stat-lbl">Dropped / Bklg</div><div class="class-stat-val">{int(c_row["dropped_packets"]):,} / {int(c_row["remaining_packets"]):,}</div></div>'
                f'<div class="class-stat"><div class="class-stat-lbl">Mean Delay</div><div class="class-stat-val">{float(c_row["average_delay_ms"]):.2f} ms</div></div>'
                f'<div class="class-stat"><div class="class-stat-lbl">Loss %</div><div class="class-stat-val">{float(c_row["packet_loss_percent"]):.2f}%</div></div>'
                f'<div class="class-stat"><div class="class-stat-lbl">Service Share</div><div class="class-stat-val">{float(c_row["service_distribution_percent"]):.1f}%</div></div>'
                f'</div></div>'
            )


def _apply_overload_preset() -> None:
    """Callback to apply overload preset values before widgets instantiate."""
    st.session_state.cfg_queue_limit = 45
    st.session_state.cfg_duration_s = 3.0
    st.session_state.cfg_subscribers = 10
    st.session_state.cfg_capacity_mbps = 10.0
    st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
    overload_settings = {
        "subscribers": 10,
        "duration_s": 3.0,
        "capacity_mbps": 10.0,
        "queue_limit": 45,
        "seed": int(st.session_state.get("cfg_seed", DEFAULT_SETTINGS["seed"])),
    }
    execute_simulation_run(DEFAULT_LEVELS.copy(), overload_settings, show_progress=False)


def _apply_reference_preset() -> None:
    """Callback to run the reference benchmark config (5/10/20 SS, 3.0s, selected queue, seed=2026)."""
    q_size = int(st.session_state.get("ref_queue_limit", 100))
    st.session_state.cfg_queue_limit = q_size
    st.session_state.cfg_duration_s = 3.0
    st.session_state.cfg_subscribers = 10
    st.session_state.cfg_capacity_mbps = 10.0
    st.session_state.cfg_seed = 2026
    st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
    ref_settings = {
        "subscribers": 10,
        "duration_s": 3.0,
        "capacity_mbps": 10.0,
        "queue_limit": q_size,
        "seed": 2026,
    }
    execute_simulation_run(DEFAULT_LEVELS.copy(), ref_settings, show_progress=False)
    st.session_state["preset_notice"] = (
        f"Loaded Reference Benchmark (Low: 5 SS / 0.50, Moderate: 10 SS / 1.00, "
        f"High: 20 SS / 1.50 · 3.0 s · 10 Mbps · Queue={q_size} · Seed=2026)."
    )


def _pick_sample_packet(packet_id: int) -> None:
    """Callback to jump directly to a sample packet without widget key conflicts."""
    st.session_state["anim_packet_id"] = int(packet_id)
    st.session_state["anim_filter"] = "All packets"


def main() -> None:
    inject_dashboard_css()

    st.html(
        '<div class="hero-header">'
        '<div>'
        '<h1 class="hero-title">📡 WiMAX MAC Scheduling &amp; Packet Flow Lab</h1>'
        '<div class="hero-sub">Interactive packet-level visualization of FCFS, Round Robin, Strict Priority, and Weighted Priority scheduling on shared arrival traces.</div>'
        '</div>'
        '<span class="scope-badge">WiMAX-Inspired MAC-Level Model · No PHY / OFDMA Layer</span>'
        '</div>'
    )

    # Initialize session defaults cleanly
    if "traffic_levels" not in st.session_state:
        st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
    for k, v in DEFAULT_SETTINGS.items():
        st.session_state.setdefault(f"cfg_{k}", v)

    # Initial quick-launch bar for Reference Benchmark run with selectable queue size
    st.session_state.setdefault("ref_queue_limit", 100)
    bar_c1, bar_c2, bar_c3 = st.columns([1.35, 0.85, 1.80])
    ref_queue_size = int(
        bar_c2.number_input(
            "Reference queue size (pkts/SS)",
            min_value=1,
            max_value=2000,
            step=5,
            key="ref_queue_limit",
            help="Queue limit per subscriber (shared across Voice, Video, Data) used when running the Reference Benchmark.",
        )
    )
    run_ref_clicked = bar_c1.button(
        f"▶ Run Reference Benchmark (5/10/20 SS · Q={ref_queue_size} · 3s)",
        type="primary",
        width="stretch",
        key="hero_reference_btn",
        help="Runs Low (5 SS, 0.50), Moderate (10 SS, 1.00), and High (20 SS, 1.50) at 3.0 s, 10 Mbps, using the chosen queue size and seed 2026 with live 4-scheduler side-by-side animation.",
    )
    if run_ref_clicked:
        st.session_state.cfg_queue_limit = ref_queue_size
        st.session_state.cfg_duration_s = 3.0
        st.session_state.cfg_subscribers = 10
        st.session_state.cfg_capacity_mbps = 10.0
        st.session_state.cfg_seed = 2026
        st.session_state.traffic_levels = DEFAULT_LEVELS.copy()
        bar_c3.success(
            f"Running Reference Benchmark live (5/10/20 SS · 0.50/1.00/1.50 · 3.0 s · Queue={ref_queue_size} · Seed=2026)..."
        )
    else:
        bar_c3.info(
            f"Pick a **Reference queue size** (currently **{ref_queue_size} pkts/SS**) and click **Run Reference Benchmark** to watch all 4 schedulers animate side-by-side."
        )

    with st.expander("⚙️ Simulation Setup & Traffic Levels", expanded=False):
        st.caption(
            "Intensity scales packet arrival rates while packet sizes stay constant. "
            "All four schedulers process the identical generated trace within each level."
        )
        levels = st.data_editor(
            st.session_state.traffic_levels,
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            column_config={
                "Traffic level": st.column_config.TextColumn(required=True),
                "Subscribers": st.column_config.NumberColumn(
                    min_value=1, max_value=50, step=1, format="%d", default=10, required=True
                ),
                "Intensity": st.column_config.NumberColumn(
                    min_value=0.01, max_value=10.0, step=0.05, format="%.2f", required=True
                ),
                "Run": st.column_config.CheckboxColumn(default=True),
            },
            key="traffic_level_editor",
        )
        st.session_state.traffic_levels = levels

        c1, c2, c3, c4, c5 = st.columns(5)
        subscribers = c1.number_input("Default SS (new rows)", 1, 50, key="cfg_subscribers")
        duration_s = c2.number_input("Duration (seconds)", 0.2, 30.0, step=0.2, key="cfg_duration_s")
        capacity_mbps = c3.number_input("Link capacity (Mbps)", 0.1, 100.0, step=0.5, key="cfg_capacity_mbps")
        queue_limit = c4.number_input("Queue / SS (packets)", 1, 2000, step=10, key="cfg_queue_limit")
        seed = c5.number_input("Random seed", 0, 2_147_483_647, key="cfg_seed")

        b1, b2, b3, _ = st.columns([1.2, 1.4, 1.3, 1.1])
        run_clicked = b1.button("▶ Run Custom Setup", type="primary", width="stretch")
        setup_ref_clicked = b2.button(
            f"🖥️ Reference Benchmark (Q={ref_queue_size})",
            width="stretch",
            on_click=_apply_reference_preset,
            help=f"Runs Low (5 SS, 0.50), Moderate (10 SS, 1.00), High (20 SS, 1.50) at 3.0s, 10 Mbps, queue limit {ref_queue_size}, seed 2026.",
        )
        b3.button(
            "🔥 Overload Preset (Q=45)",
            width="stretch",
            on_click=_apply_overload_preset,
            help="Sets queue limit to 45 packets/SS so Moderate & High loads produce heavy queue-overflow drops.",
        )

    live_slot = st.empty()

    if run_ref_clicked:
        ref_settings = {
            "subscribers": 10,
            "duration_s": 3.0,
            "capacity_mbps": 10.0,
            "queue_limit": ref_queue_size,
            "seed": 2026,
        }
        execute_simulation_run(
            DEFAULT_LEVELS.copy(),
            ref_settings,
            show_progress=False,
            live_slot=live_slot,
            animate_replay=True,
        )
        st.session_state["anim_mode"] = "Compare All 4 Schedulers (Same Packet ID)"
    elif run_clicked:
        selected = levels.copy()
        selected["Traffic level"] = selected["Traffic level"].fillna("").astype(str).str.strip()
        selected["Subscribers"] = pd.to_numeric(selected.get("Subscribers", subscribers), errors="coerce").fillna(subscribers).astype(int)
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
                "subscribers": int(subscribers),
                "duration_s": float(duration_s),
                "capacity_mbps": float(capacity_mbps),
                "queue_limit": int(queue_limit),
                "seed": int(seed),
            }
            execute_simulation_run(
                selected,
                settings,
                show_progress=False,
                live_slot=live_slot,
                animate_replay=True,
            )

    # Auto-run default simulation once on startup so dashboard is immediately interactive
    if "simulation_run" not in st.session_state:
        execute_simulation_run(DEFAULT_LEVELS.copy(), dict(DEFAULT_SETTINGS), show_progress=False)

    run = st.session_state.simulation_run
    summary = run["summary"]
    class_summary = run["class_summary"]
    flows = run["flows"]
    journeys = run["journeys"]
    settings = run["settings"]

    # =========================================================================
    # SECTION 1: INTERACTIVE PACKET FLOW ANIMATION (HERO)
    # =========================================================================
    st.markdown(
        '<div class="section-banner"><h2>Interactive WiMAX Packet-Flow Visualizer</h2>'
        '<p>Inspect an actual generated packet step by step through Generation, Arrival, Queue Admission, MAC Scheduling, Frame TX, and Final Result.</p></div>',
        unsafe_allow_html=True,
    )

    scenarios = summary["scenario"].drop_duplicates().tolist()
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.1, 1.5, 1.2, 1.2])
    scenario = ctrl1.selectbox(
        "Traffic level",
        scenarios,
        index=len(scenarios) - 1 if len(scenarios) > 1 else 0,
        key="anim_scenario",
    )
    view_mode = ctrl2.radio(
        "Visualization mode",
        ["Single Scheduler (6-Stage Journey)", "Compare All 4 Schedulers (Same Packet ID)"],
        horizontal=True,
        key="anim_mode",
    )
    selected_scheduler = ctrl3.selectbox(
        "MAC Scheduler",
        list(ALGORITHMS.keys()),
        disabled=(view_mode != "Single Scheduler (6-Stage Journey)"),
        key="anim_scheduler",
    )
    filter_options = [
        "All packets",
        "Transmitted",
        "Overflow drop",
        "Backlog at end",
        "Voice",
        "Video",
        "Data",
    ]
    if view_mode != "Single Scheduler (6-Stage Journey)":
        filter_options.append("Different outcomes across schedulers")
    pkt_filter = ctrl4.selectbox("Filter packets", filter_options, key="anim_filter")

    active_df = flows[(scenario, selected_scheduler)]
    if active_df.empty:
        st.info("No packets were generated for this traffic level. Increase intensity or duration.")
    else:
        filtered_df = active_df.copy()
        if pkt_filter == "Transmitted":
            filtered_df = filtered_df[filtered_df["outcome"] == "Transmitted"]
        elif pkt_filter == "Overflow drop":
            filtered_df = filtered_df[filtered_df["outcome"] == "Overflow drop"]
        elif pkt_filter == "Backlog at end":
            filtered_df = filtered_df[filtered_df["outcome"] == "Backlog at end"]
        elif pkt_filter in ("Voice", "Video", "Data"):
            filtered_df = filtered_df[filtered_df["traffic_type"] == pkt_filter.lower()]
        elif pkt_filter == "Different outcomes across schedulers":
            outcome_sets = {}
            for alg in ALGORITHMS:
                outcome_sets[alg] = flows[(scenario, alg)].set_index("packet_id")["outcome"]
            comp_df = pd.DataFrame(outcome_sets)
            diff_ids = comp_df[comp_df.nunique(axis=1) > 1].index.tolist()
            filtered_df = filtered_df[filtered_df["packet_id"].isin(diff_ids)]

        if filtered_df.empty:
            st.warning(
                f"No packets match '{pkt_filter}' in {scenario} ({selected_scheduler}). "
                "Try 'High load', or use 'Overload Preset (Queue=45)' in Simulation Setup to inspect overflow drops."
            )
            filtered_df = active_df

        # Quick-pick sample buttons for demonstrations & verification
        q_cols = st.columns(6)
        samples = [
            ("Voice Sample", active_df[active_df["traffic_type"] == "voice"]),
            ("Video Sample", active_df[active_df["traffic_type"] == "video"]),
            ("Data Sample", active_df[active_df["traffic_type"] == "data"]),
            ("Transmitted", active_df[active_df["outcome"] == "Transmitted"]),
            ("Overflow Drop", active_df[active_df["outcome"] == "Overflow drop"]),
            ("Backlog", active_df[active_df["outcome"] == "Backlog at end"]),
        ]
        for col_w, (btn_label, subset) in zip(q_cols, samples):
            has_sample = not subset.empty
            pick_pid = int(subset.iloc[min(len(subset) - 1, max(0, len(subset) // 4))]["packet_id"]) if has_sample else 0
            col_w.button(
                btn_label,
                disabled=not has_sample,
                width="stretch",
                key=f"quick_{btn_label}",
                on_click=_pick_sample_packet,
                args=(pick_pid,),
            )

        packet_ids = filtered_df["packet_id"].astype(int).tolist()
        if st.session_state.get("anim_packet_id") not in packet_ids:
            st.session_state["anim_packet_id"] = packet_ids[0]

        row_lookup = filtered_df.set_index("packet_id").to_dict("index")

        def format_pkt(pid: int) -> str:
            r = row_lookup[pid]
            return (
                f"#{pid:,} · SS-{int(r['subscriber_id']):02d} · "
                f"{str(r['traffic_type']).title()} ({int(r['size_bytes']):,} B) · "
                f"t={float(r['arrival_time_s']):.4f}s · {r['outcome']}"
            )

        sel_c1, sel_c2 = st.columns([2.2, 1.3])
        chosen_pid = sel_c1.selectbox(
            f"Select packet ({len(packet_ids):,} matching)",
            packet_ids,
            index=packet_ids.index(st.session_state["anim_packet_id"]),
            format_func=format_pkt,
            key="packet_selectbox",
        )
        st.session_state["anim_packet_id"] = int(chosen_pid)

        if len(packet_ids) > 1:
            idx_pos = sel_c2.slider(
                "Browse trace position",
                0,
                len(packet_ids) - 1,
                packet_ids.index(chosen_pid),
                key="packet_pos_slider",
            )
            if packet_ids[idx_pos] != chosen_pid:
                st.session_state["anim_packet_id"] = int(packet_ids[idx_pos])
                chosen_pid = packet_ids[idx_pos]

        if view_mode == "Single Scheduler (6-Stage Journey)":
            journey = journeys[(scenario, selected_scheduler)][int(chosen_pid)]
            payload = build_single_packet_payload(journey, selected_scheduler, scenario)
            render_single_packet_animation(payload, height=960)
        else:
            sched_journeys = {name: journeys[(scenario, name)] for name in ALGORITHMS}
            scen_summary_df = summary[summary["scenario"] == scenario]
            payload = build_comparison_payload(
                int(chosen_pid), sched_journeys, scenario, scenario_summary=scen_summary_df
            )
            render_comparison_animation(payload, height=900)

    # =========================================================================
    # SECTION 2: PERFORMANCE SUMMARY (BELOW ANIMATION)
    # =========================================================================
    render_performance_summary(summary, class_summary, scenario, selected_scheduler)

    # =========================================================================
    # SECTION 3: SCHEDULER COMPARISON & TRAFFIC-CLASS ANALYTICS
    # =========================================================================
    st.markdown(
        '<div class="section-banner"><h2>Scheduler Comparison &amp; Class Analytics</h2>'
        '<p>Compare throughput, delay, queue-overflow loss, and subscriber fairness across all traffic levels.</p></div>',
        unsafe_allow_html=True,
    )

    tab_terminal, tab_charts, tab_classes, tab_table, tab_exports = st.tabs(
        [
            "📊 Scenario Summary & Percentages",
            "📈 Metric Charts",
            "📶 Voice, Video & Data",
            "📋 Full Table",
            "💾 Exports & Artifacts",
        ]
    )

    with tab_terminal:
        for scen_name in scenarios:
            scen_sum = summary[summary["scenario"] == scen_name]
            scen_cls = class_summary[class_summary["scenario"] == scen_name]
            first_row = scen_sum.iloc[0]
            st.markdown(
                f"#### {scen_name} · {int(first_row['subscribers'])} Subscribers · "
                f"{float(first_row['traffic_intensity']):.2f}x Intensity · "
                f"Expected Load {float(first_row['expected_offered_load_mbps']):.3f} Mbps"
            )

            # Visual percentage calculation cards per scheduler
            pct_cols = st.columns(4)
            for idx_alg, alg_name in enumerate(ALGORITHMS.keys()):
                alg_sub = scen_sum[scen_sum["algorithm"] == alg_name]
                if alg_sub.empty:
                    continue
                r = alg_sub.iloc[0]
                gen_cnt = max(1, int(r["generated_packets"]))
                deliv_cnt = int(r["delivered_packets"])
                drop_cnt = int(r["dropped_packets"])
                bklg_cnt = int(r["queued_at_end"])
                deliv_pct = 100.0 * deliv_cnt / gen_cnt
                loss_pct = float(r["packet_loss_percent"])
                bklg_pct = 100.0 * bklg_cnt / gen_cnt
                util_pct = min(100.0, float(r["bandwidth_utilization_percent"]))
                alg_col = ALGORITHM_COLORS[alg_name]

                with pct_cols[idx_alg]:
                    st.html(
                        f'<div class="class-card" style="border-top:3px solid {alg_col};margin-bottom:10px;">'
                        f'<div class="class-card-hdr">'
                        f'<span style="color:#f8fafc;">{alg_name}</span>'
                        f'<span style="color:{alg_col};font-size:0.84rem;">{float(r["throughput_mbps"]):.3f} Mbps</span>'
                        f'</div>'
                        f'<div style="font-size:11px;color:#94a3b8;display:flex;justify-content:space-between;">'
                        f'<span>Delivered ({deliv_cnt:,}/{gen_cnt:,})</span>'
                        f'<span style="color:#34d399;font-weight:700;">{deliv_pct:.2f}%</span>'
                        f'</div>'
                        f'<div style="height:6px;border-radius:999px;background:#1e293b;margin:3px 0 7px 0;overflow:hidden;">'
                        f'<div style="height:100%;width:{deliv_pct:.2f}%;background:#10b981;"></div>'
                        f'</div>'
                        f'<div style="font-size:11px;color:#94a3b8;display:flex;justify-content:space-between;">'
                        f'<span>Overflow Loss ({drop_cnt:,}/{gen_cnt:,})</span>'
                        f'<span style="color:#f87171;font-weight:700;">{loss_pct:.2f}%</span>'
                        f'</div>'
                        f'<div style="height:6px;border-radius:999px;background:#1e293b;margin:3px 0 7px 0;overflow:hidden;">'
                        f'<div style="height:100%;width:{min(100.0, loss_pct):.2f}%;background:#ef4444;"></div>'
                        f'</div>'
                        f'<div style="font-size:11px;color:#94a3b8;display:flex;justify-content:space-between;">'
                        f'<span>End Backlog ({bklg_cnt:,}/{gen_cnt:,})</span>'
                        f'<span style="color:#fbbf24;font-weight:700;">{bklg_pct:.2f}%</span>'
                        f'</div>'
                        f'<div style="height:6px;border-radius:999px;background:#1e293b;margin:3px 0 7px 0;overflow:hidden;">'
                        f'<div style="height:100%;width:{min(100.0, bklg_pct):.2f}%;background:#f59e0b;"></div>'
                        f'</div>'
                        f'<div style="font-size:11px;color:#94a3b8;display:flex;justify-content:space-between;">'
                        f'<span>Link Utilization</span>'
                        f'<span style="color:#38bdf8;font-weight:700;">{util_pct:.2f}%</span>'
                        f'</div>'
                        f'<div style="height:6px;border-radius:999px;background:#1e293b;margin-top:3px;overflow:hidden;">'
                        f'<div style="height:100%;width:{util_pct:.2f}%;background:#38bdf8;"></div>'
                        f'</div>'
                        f'</div>'
                    )

            comp_df = scen_sum[
                [
                    "algorithm",
                    "throughput_mbps",
                    "delivered_bytes",
                    "average_delay_ms",
                    "packet_loss_percent",
                    "bandwidth_utilization_percent",
                    "jain_fairness",
                ]
            ].rename(
                columns={
                    "algorithm": "Algorithm",
                    "throughput_mbps": "Throughput Mbps",
                    "delivered_bytes": "Bytes sent",
                    "average_delay_ms": "Delay ms",
                    "packet_loss_percent": "Loss %",
                    "bandwidth_utilization_percent": "Utilization %",
                    "jain_fairness": "Fairness",
                }
            )
            st.dataframe(
                comp_df,
                hide_index=True,
                width="stretch",
                column_config={
                    "Throughput Mbps": st.column_config.NumberColumn(format="%.3f"),
                    "Bytes sent": st.column_config.NumberColumn(format="%d"),
                    "Delay ms": st.column_config.NumberColumn(format="%.2f"),
                    "Loss %": st.column_config.NumberColumn(format="%.2f%%"),
                    "Utilization %": st.column_config.NumberColumn(format="%.2f%%"),
                    "Fairness": st.column_config.NumberColumn(format="%.3f"),
                },
            )

            payload_rows = []
            for kind in ("voice", "video", "data"):
                k_rows = scen_cls[scen_cls["traffic_type"] == kind]
                if k_rows.empty:
                    continue
                common = k_rows.iloc[0]
                tx_map = {r["algorithm"]: int(r["transmitted_bytes"]) for _, r in k_rows.iterrows()}
                payload_rows.append(
                    {
                        "Class": kind.title(),
                        "Gen pkts": int(common["generated_packets"]),
                        "Gen bytes": int(common["generated_bytes"]),
                        "FCFS tx B": tx_map.get("FCFS", 0),
                        "RR tx B": tx_map.get("Round Robin", 0),
                        "Strict tx B": tx_map.get("Strict Priority", 0),
                        "Weighted tx B": tx_map.get("Weighted Priority", 0),
                    }
                )
            st.dataframe(pd.DataFrame(payload_rows), hide_index=True, width="stretch")

        with st.expander("Raw terminal text summary (for report copy)", expanded=False):
            replay_sched = st.selectbox(
                "Packet-transfer replay scheduler",
                list(ALGORITHMS.keys()),
                index=list(ALGORITHMS.keys()).index("Weighted Priority"),
                key="terminal_replay_scheduler",
            )
            for scen_name in scenarios:
                scen_sum = summary[summary["scenario"] == scen_name]
                scen_cls = class_summary[class_summary["scenario"] == scen_name]
                replay_df = flows[(scen_name, replay_sched)]
                st.code(
                    format_terminal_scenario_summary(
                        scen_name, scen_sum, scen_cls, replay_df, replay_scheduler=replay_sched
                    ),
                    language="text",
                )

    with tab_charts:
        fig = make_metric_grid(summary, settings["capacity_mbps"])
        st.plotly_chart(fig, width="stretch")

    with tab_classes:
        class_scenario = st.selectbox(
            "Traffic level for class analysis",
            scenarios,
            index=scenarios.index(scenario) if scenario in scenarios else 0,
            key="class_analysis_scenario",
        )
        class_view = class_summary[class_summary.scenario == class_scenario]
        class_figure = px.bar(
            class_view,
            x="traffic_type",
            y="throughput_mbps",
            color="algorithm",
            barmode="group",
            color_discrete_map=ALGORITHM_COLORS,
            labels={
                "traffic_type": "Traffic class",
                "throughput_mbps": "Delivered throughput (Mbps)",
                "algorithm": "Scheduler",
            },
            title=f"Delivered voice, video, and data throughput — {class_scenario}",
            template="plotly_dark",
        )
        class_figure.update_layout(
            paper_bgcolor="#0c162b",
            plot_bgcolor="#081020",
            font={"color": "#e2e8f0"},
        )
        st.plotly_chart(class_figure, width="stretch")
        class_table = class_view[
            [
                "algorithm",
                "traffic_type",
                "generated_packets",
                "generated_bytes",
                "transmitted_packets",
                "transmitted_bytes",
                "dropped_packets",
                "remaining_packets",
                "throughput_mbps",
                "average_delay_ms",
            ]
        ].rename(
            columns={
                "algorithm": "Scheduler",
                "traffic_type": "Class",
                "generated_packets": "Generated packets",
                "generated_bytes": "Generated bytes",
                "transmitted_packets": "Sent packets",
                "transmitted_bytes": "Sent bytes",
                "dropped_packets": "Dropped",
                "remaining_packets": "Backlog",
                "throughput_mbps": "Throughput Mbps",
                "average_delay_ms": "Mean delay ms",
            }
        )
        st.dataframe(class_table, hide_index=True, width="stretch")

    with tab_table:
        table = summary[
            [
                "scenario",
                "subscribers",
                "algorithm",
                "generated_packets",
                "delivered_packets",
                "delivered_bytes",
                "dropped_packets",
                "queued_at_end",
                "offered_load_mbps",
                "throughput_mbps",
                "average_delay_ms",
                "p95_delay_ms",
                "packet_loss_percent",
                "jain_fairness",
            ]
        ].rename(
            columns={
                "scenario": "Traffic level",
                "subscribers": "Subscribers",
                "algorithm": "Scheduler",
                "generated_packets": "Generated",
                "delivered_packets": "Sent packets",
                "delivered_bytes": "Sent bytes",
                "dropped_packets": "Dropped",
                "queued_at_end": "Backlog",
                "offered_load_mbps": "Actual offered Mbps",
                "throughput_mbps": "Throughput Mbps",
                "average_delay_ms": "Mean delay ms",
                "p95_delay_ms": "P95 delay ms",
                "packet_loss_percent": "Loss %",
                "jain_fairness": "Fairness",
            }
        )
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                "Actual offered Mbps": st.column_config.NumberColumn(format="%.3f"),
                "Throughput Mbps": st.column_config.NumberColumn(format="%.3f"),
                "Mean delay ms": st.column_config.NumberColumn(format="%.2f"),
                "P95 delay ms": st.column_config.NumberColumn(format="%.2f"),
                "Loss %": st.column_config.NumberColumn(format="%.2f"),
                "Fairness": st.column_config.NumberColumn(format="%.3f"),
            },
        )

    with tab_exports:
        st.success(f"Run outputs saved to: {run['artifact_dir']}")
        d1, d2, d3, d4 = st.columns(4)
        d1.download_button(
            "Download comparison graph (HTML)",
            (Path(run["artifact_dir"]) / "comparison.html").read_bytes(),
            "comparison.html",
            "text/html",
            width="stretch",
        )
        d2.download_button(
            "Download full packet-flow (CSV)",
            run["combined_flow"].to_csv(index=False),
            "packet_flow_all.csv",
            "text/csv",
            width="stretch",
        )
        d3.download_button(
            "Download comparison table (CSV)",
            table.to_csv(index=False),
            "scheduler_comparison.csv",
            "text/csv",
            width="stretch",
        )
        scen_flow = pd.concat(
            [flows[(scenario, name)].assign(scenario=scenario, scheduler=name) for name in ALGORITHMS],
            ignore_index=True,
        )
        d4.download_button(
            f"Download {scenario} packet flow (CSV)",
            scen_flow.to_csv(index=False),
            f"{scenario.lower().replace(' ', '_')}_packet_flow.csv",
            "text/csv",
            width="stretch",
        )

    st.caption(
        "Educational WiMAX-inspired MAC-level simulation. Models packet queues and frame scheduling; "
        "does not simulate the physical radio layer or claim IEEE 802.16 compliance."
    )


if __name__ == "__main__":
    main()
