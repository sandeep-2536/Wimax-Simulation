"""Terminal entry point: run three Week 4 scenarios and build a results report."""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd

from config import SimulationConfig
from wimax_mac.simulation import generate_trace, run_simulation
from wimax_mac.schedulers import (
    FIFOScheduler, RoundRobinScheduler, PriorityScheduler, WeightedPriorityScheduler,
)

SCHEDULERS = [FIFOScheduler, RoundRobinScheduler, PriorityScheduler, WeightedPriorityScheduler]
ALGORITHM_COLORS = {
    "FIFO": "#1f77b4", "Round Robin": "#ff7f0e",
    "Strict Priority": "#2ca02c", "Weighted Priority": "#d62728",
}
SCENARIOS = [
    ("Low load", 5, 0.50),
    ("Moderate load", 10, 1.00),
    ("High load", 20, 1.50),
]

def architecture_image(path):
    fig, ax = plt.subplots(figsize=(12, 5.3)); ax.set_xlim(0, 12); ax.set_ylim(0, 6); ax.axis("off")
    nodes = [
        (0.3, 3.9, 2.0, 1.1, "Configuration\nusers · rates · capacity", "#dbeafe"),
        (2.8, 3.9, 2.0, 1.1, "Traffic generator\nseeded packet arrivals", "#dcfce7"),
        (5.3, 3.9, 2.0, 1.1, "Subscriber queues\nvoice · video · data", "#fef3c7"),
        (7.8, 3.9, 1.8, 1.1, "MAC scheduler\nFIFO · RR · Priority", "#fce7f3"),
        (10.0, 3.9, 1.7, 1.1, "Frame service\nfinite bit budget", "#ede9fe"),
        (4.0, 1.0, 2.5, 1.1, "Performance metrics\nthroughput · delay · loss · fairness", "#cffafe"),
        (7.3, 1.0, 2.6, 1.1, "Week 4 outputs\nCSV · graphs · report", "#e5e7eb"),
    ]
    for x,y,w,h,label,color in nodes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.12",facecolor=color,edgecolor="#334155",linewidth=1.2))
        ax.text(x+w/2,y+h/2,label,ha="center",va="center",fontsize=9)
    def arrow(a,b): ax.annotate("",xy=b,xytext=a,arrowprops={"arrowstyle":"->","lw":1.6,"color":"#475569"})
    arrow((2.3,4.45),(2.8,4.45));arrow((4.8,4.45),(5.3,4.45));arrow((7.3,4.45),(7.8,4.45));arrow((9.6,4.45),(10,4.45))
    arrow((10.8,3.8),(9.1,2.25));arrow((6.5,1.55),(7.3,1.55))
    ax.text(6,5.55,"WiMAX-inspired MAC-level simulation architecture",ha="center",fontsize=15,weight="bold")
    ax.text(6,.35,"Same seeded arrival trace is reused for every scheduler within a scenario.",ha="center",fontsize=9,color="#475569")
    fig.tight_layout();fig.savefig(path,dpi=180,bbox_inches="tight");plt.close(fig)

def print_table(headers, rows, widths):
    border="    +"+"+".join("-"*(w+2) for w in widths)+"+"
    def line(values):
        return "    | "+" | ".join(str(v).ljust(w) for v,w in zip(values,widths))+" |"
    print(border);print(line(headers));print(border)
    for row in rows: print(line(row))
    print(border)

def packet_flow_records(bs):
    """Join actual arrival, transmission, drop, and end-backlog events by packet ID."""
    arrivals={item["packet_id"]:item for item in bs.arrival_log}
    transmitted={item["packet_id"]:item for item in bs.transmission_log}
    dropped={item["packet_id"]:item for item in bs.drop_log}
    remaining={}
    for sid,station in bs.subscribers.items():
        for queue in station.queues.values():
            for packet in queue: remaining[packet.packet_id]=(packet,sid,station.queued_packets())
    records=[]
    for packet_id,arrival in arrivals.items():
        row={"packet_id":packet_id,"subscriber_id":arrival["subscriber_id"],
             "traffic_type":arrival["traffic_type"],"size_bytes":arrival["size_bytes"],
             "arrival_time_s":arrival["time_s"],"admitted":arrival["admitted"],
             "queue_length_after_arrival":arrival["queue_length_after"],
             "subscriber_queue_after_arrival":arrival["subscriber_queue_after"],
             "outcome":"admission dropped" if not arrival["admitted"] else "backlog",
             "transmit_time_s":"","frame":"","delay_ms":"","queue_before":"",
             "queue_after":"","scheduler_decision":"","drop_reason":"",
             "final_subscriber_queue_packets":""}
        if packet_id in transmitted:
            tx=transmitted[packet_id];row.update(outcome="transmitted",transmit_time_s=tx["time_s"],
                frame=tx["frame"],delay_ms=tx["delay_ms"],queue_before=tx["queue_before"],
                queue_after=tx["queue_after"],scheduler_decision=tx["decision"])
        elif packet_id in dropped:
            row["outcome"]="overflow drop";row["drop_reason"]=dropped[packet_id]["reason"]
        elif packet_id in remaining:
            row["final_subscriber_queue_packets"]=remaining[packet_id][2]
        records.append(row)
    return records

def print_packet_flow(records, per_outcome=5):
    states=("transmitted","overflow drop","admission dropped","backlog")
    for state in states:
        examples=[row for row in records if row["outcome"]==state][:per_outcome]
        if not examples: continue
        print(f"    {state.title()} packets (showing {len(examples)}):")
        for row in examples:
            base=(f"      pkt {row['packet_id']} SS-{row['subscriber_id']:02} "
                  f"{row['traffic_type']} {row['size_bytes']}B arrived {row['arrival_time_s']:.4f}s")
            if state=="transmitted":
                print(base+f" -> admitted(SS-Q={row['subscriber_queue_after_arrival']}, network-Q={row['queue_length_after_arrival']}) -> sent {row['transmit_time_s']:.4f}s, frame {row['frame']}, delay {row['delay_ms']:.2f}ms, SS-Q {row['queue_before']}->{row['queue_after']}")
                print(f"        Decision: {row['scheduler_decision']}")
            elif state=="overflow drop":
                print(base+f" -> dropped on admission ({row['drop_reason']})")
            elif state=="admission dropped":
                print(base+" -> rejected (subscriber buffer full)")
            else:
                print(base+f" -> admitted, still queued at end (SS queue={row['final_subscriber_queue_packets']})")

def animate_terminal_packet(row, scheduler, travel_steps=12):
    """Animate one real transmission record in the terminal, then print its parameters."""
    sid=int(row["subscriber_id"]);packet_id=int(row["packet_id"])
    kind=str(row["traffic_type"]).upper();size=int(row["size_bytes"])
    width=24
    for position in range(width+1):
        track="."*position+"o"+"."*(width-position)
        sys.stdout.write(f"\r      SS-{sid:02} [{kind} #{packet_id}, {size} B] |{track}|> BS")
        sys.stdout.flush()
        time.sleep(0.025)
    print()
    print(f"        arrived={float(row['arrival_time_s']):.4f}s  sent={float(row['transmit_time_s']):.4f}s  "
          f"frame={int(row['frame'])}  delay={float(row['delay_ms']):.2f}ms  "
          f"queue={int(row['queue_before'])}->{int(row['queue_after'])}")
    print(f"        scheduler decision: {row['scheduler_decision']}")

def prompt_value(label, default, cast, valid):
    while True:
        raw=input(f"{label} [{default}]: ").strip()
        if not raw: return default
        try: value=cast(raw)
        except ValueError:
            print("  Enter a valid value.");continue
        if valid(value): return value
        print("  Value is outside the allowed range.")

def manual_simulation():
    defaults=SimulationConfig()
    print("\nManual WiMAX MAC simulation setup (blank input uses the default).")
    subscribers=prompt_value("Subscriber count (5-50)",10,int,lambda x:5<=x<=50)
    intensity=prompt_value("Traffic intensity multiplier",1.0,float,lambda x:0<x<=10)
    duration=prompt_value("Simulation duration in seconds",3.0,float,lambda x:0<x<=3600)
    capacity=prompt_value("Base station capacity in Mbps",10.0,float,lambda x:0<x<=1000)
    queue_limit=prompt_value("Queue limit per subscriber in packets",defaults.queue_limit_packets_per_ss,int,lambda x:x>0)
    seed=prompt_value("Random seed",2026,int,lambda x:x>=0)
    sample_count=prompt_value("Packet flow samples per outcome (0 disables display)",5,int,lambda x:0<=x<=100)
    options={"fifo":FIFOScheduler,"round robin":RoundRobinScheduler,
             "strict priority":PriorityScheduler,"weighted priority":WeightedPriorityScheduler}
    while True:
        selection=input("Algorithms [all, FIFO, Round Robin, Strict Priority, Weighted Priority]: ").strip()
        if not selection: selection="all"
        if selection.lower()=="all": selected=list(options.values());break
        names=[name.strip().lower() for name in selection.split(",")]
        if names and all(name in options for name in names):
            selected=[options[name] for name in names];break
        print("  Use 'all' or comma-separated algorithm names from the list.")
    cfg=SimulationConfig(num_subscribers=subscribers,duration_s=duration,
        link_rate_bps=capacity*1_000_000,queue_limit_packets_per_ss=queue_limit,
        seed=seed,traffic_intensity=intensity)
    trace=generate_trace(cfg)
    run_dir=Path("results/manual")/datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True,exist_ok=True)
    summary=[]
    print(f"\nConfiguration: {subscribers} subscribers, intensity={intensity:.2f}, duration={duration:g}s, capacity={capacity:g} Mbps, queue limit={queue_limit} packets/subscriber, seed={seed}.")
    print(f"Arrival rates per subscriber: voice={cfg.traffic.voice_pps*intensity:g}, video={cfg.traffic.video_pps*intensity:g}, data={cfg.traffic.data_pps*intensity:g} packets/s.")
    print(f"Packet sizes: voice={cfg.traffic.voice_size_bytes} B, video={cfg.traffic.video_size_bytes} B, data={cfg.traffic.data_size_bytes} B.")
    print(f"\nGenerated one shared trace: {len(trace):,} packets; expected offered load={cfg.expected_offered_mbps_per_subscriber*subscribers:.3f} Mbps.")
    print("Each selected scheduler will process this same trace.")
    for factory in selected:
        scheduler=factory(cfg.weighted_priorities) if factory is WeightedPriorityScheduler else factory()
        result,bs=run_simulation(cfg,scheduler,trace)
        summary.append({key:value for key,value in result.items() if not isinstance(value,(list,dict))})
        stem=scheduler.name.lower().replace(" ","_")
        records=packet_flow_records(bs)
        pd.DataFrame(bs.transmission_log).to_csv(run_dir/f"{stem}_transmissions.csv",index=False)
        pd.DataFrame(bs.drop_log).to_csv(run_dir/f"{stem}_drops.csv",index=False)
        pd.DataFrame(records).to_csv(run_dir/f"{stem}_packet_flow.csv",index=False)
        pd.DataFrame(result["per_subscriber"]).to_csv(run_dir/f"{stem}_subscribers.csv",index=False)
        pd.DataFrame(result["per_traffic_class"]).to_csv(run_dir/f"{stem}_traffic_classes.csv",index=False)
        print(f"\n{scheduler.name}: throughput={result['throughput_mbps']:.3f} Mbps, delay={result['average_delay_ms']:.2f} ms, loss={result['packet_loss_percent']:.2f}%, backlog={result['queued_at_end']}")
        if sample_count:
            print_packet_flow(records,sample_count)
            transmitted=next((record for record in records if record["outcome"]=="transmitted"),None)
            if transmitted: animate_terminal_packet(transmitted,scheduler.name)
    pd.DataFrame(summary).to_csv(run_dir/"summary.csv",index=False)
    manual_metric_charts(pd.DataFrame(summary),run_dir)
    manifest={"subscribers":subscribers,"traffic_intensity":intensity,"duration_s":duration,
        "capacity_mbps":capacity,"queue_limit_packets_per_subscriber":queue_limit,"seed":seed,
        "trace_packets":len(trace),"algorithms":[factory().name for factory in selected],
        "traffic_rates_pps_per_subscriber":{"voice":cfg.traffic.voice_pps*intensity,
            "video":cfg.traffic.video_pps*intensity,"data":cfg.traffic.data_pps*intensity}}
    (run_dir/"configuration.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(f"\nManual run files, packet-flow CSVs, and comparison graphs saved in: {run_dir.resolve()}")

def manual_metric_charts(df, folder):
    """Create readable comparison PNGs for a user-configured manual run."""
    specs=[("throughput_mbps","Throughput (Mbps)"),
           ("average_delay_ms","Mean packet delay (ms)"),
           ("packet_loss_percent","Packet loss (%)"),
           ("jain_fairness","Subscriber fairness (Jain index)")]
    colors=[ALGORITHM_COLORS.get(name,"#64748b") for name in df.algorithm]
    for column,title in specs:
        fig,ax=plt.subplots(figsize=(8,4.5))
        bars=ax.bar(df.algorithm,df[column],color=colors)
        ax.bar_label(bars,fmt="%.2f",padding=3,fontsize=9)
        ax.set_title(title);ax.set_ylabel(title);ax.set_xlabel("Scheduler")
        ax.tick_params(axis="x",rotation=12);ax.grid(axis="y",alpha=.25)
        ax.set_ylim(bottom=0,top=max(.1,float(df[column].max())*1.2))
        fig.tight_layout();fig.savefig(folder/f"manual_{column}.png",dpi=180);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for ax,(column,title) in zip(axes.flat,specs):
        bars=ax.bar(df.algorithm,df[column],color=colors)
        ax.bar_label(bars,fmt="%.2f",padding=2,fontsize=8)
        ax.set_title(title);ax.tick_params(axis="x",rotation=15);ax.grid(axis="y",alpha=.25)
        ax.set_ylim(bottom=0,top=max(.1,float(df[column].max())*1.2))
    fig.suptitle("Manual scheduler comparison")
    fig.tight_layout();fig.savefig(folder/"manual_comparison_overview.png",dpi=180);plt.close(fig)

def metric_charts(df, folder):
    specs=[("throughput_mbps","Successfully delivered throughput (Mbps)","throughput"),
           ("average_delay_ms","Average packet delay (ms)","delay"),
           ("packet_loss_percent","Queue overflow loss (%)","packet_loss"),
           ("jain_fairness","Jain fairness index","fairness")]
    for col,title,name in specs:
        fig,ax=plt.subplots(figsize=(8.5,5))
        if col=="packet_loss_percent":
            # Grouped bars and numeric labels make close values and exact zeros
            # easy to compare with the terminal and CSV output.
            algorithms=[factory().name for factory in SCHEDULERS]
            scenario_names=[s[0] for s in SCENARIOS]
            positions=list(range(len(scenario_names)));bar_width=.19
            for i,algorithm in enumerate(algorithms):
                values=[float(df.loc[(df.scenario==scenario)&(df.algorithm==algorithm),col].iloc[0]) for scenario in scenario_names]
                offset=(i-(len(algorithms)-1)/2)*bar_width
                bars=ax.bar([x+offset for x in positions],values,bar_width,label=algorithm,color=ALGORITHM_COLORS[algorithm])
                for bar,value in zip(bars,values):
                    ax.annotate(f"{value:.2f}%",(bar.get_x()+bar.get_width()/2,bar.get_height()),
                                xytext=(0,3),textcoords="offset points",ha="center",va="bottom",fontsize=8,rotation=35)
            ax.set_xticks(positions,scenario_names)
            ax.set_ylim(bottom=0,top=max(.1,float(df[col].max())*1.25))
        else:
            for algorithm, group in df.groupby("algorithm",sort=False):
                group=group.set_index("scenario").reindex([s[0] for s in SCENARIOS]).reset_index()
                ax.plot(group["scenario"],group[col],marker="o",linewidth=2,label=algorithm,color=ALGORITHM_COLORS[algorithm])
        ax.set_title(title);ax.set_xlabel("Test scenario");ax.set_ylabel(title);ax.grid(True,alpha=.3);ax.legend()
        fig.tight_layout();fig.savefig(folder/f"{name}_comparison.png",dpi=180);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(13,8))
    overview_specs=[("throughput_mbps","Throughput (Mbps)"),("average_delay_ms","Average delay (ms)"),
                    ("packet_loss_percent","Packet loss (%)"),("jain_fairness","Jain fairness")]
    for ax,(column,title) in zip(axes.flat,overview_specs):
        for algorithm,group in df.groupby("algorithm",sort=False):
            ordered=group.set_index("scenario").reindex([s[0] for s in SCENARIOS]).reset_index()
            ax.plot(ordered.scenario,ordered[column],marker="o",linewidth=2,label=algorithm,color=ALGORITHM_COLORS[algorithm])
        ax.set_title(title);ax.grid(True,alpha=.3);ax.tick_params(axis="x",rotation=12)
        if column=="packet_loss_percent": ax.set_ylim(bottom=0,top=max(.1,float(df[column].max())*1.25))
    axes[0,0].legend(fontsize=8)
    fig.suptitle("All four scheduling algorithms across the three load scenarios",fontsize=14)
    fig.tight_layout();fig.savefig(folder/"comparison_overview.png",dpi=180);plt.close(fig)

def analyze_results(df, cfg):
    low=df[df.scenario=="Low load"]
    moderate=df[df.scenario=="Moderate load"]
    high=df[df.scenario=="High load"]
    rr=moderate[moderate.algorithm=="Round Robin"].iloc[0]
    strict=moderate[moderate.algorithm=="Strict Priority"].iloc[0]
    moderate_loss_min=float(moderate.packet_loss_percent.min())
    moderate_loss_max=float(moderate.packet_loss_percent.max())
    moderate_backlog_min=int(moderate.queued_at_end.min())
    moderate_backlog_max=int(moderate.queued_at_end.max())
    high_best=high.loc[high.throughput_mbps.idxmax()]
    high_low_loss=high.loc[high.packet_loss_percent.idxmin()]
    generated_low=int(low.generated_packets.iloc[0])
    delivered_low_min=int(low.delivered_packets.min());delivered_low_max=int(low.delivered_packets.max())
    low_drops_max=int(low.dropped_packets.max())
    expected_high=cfg.expected_offered_mbps_per_subscriber*20*1.5
    return [
        f"Low load: each scheduler generated {generated_low} packets and delivered between {delivered_low_min} and {delivered_low_max}; the largest overflow-drop count was {low_drops_max}.",
        f"Moderate load: Round Robin delivered {rr.throughput_mbps:.3f} Mbps at {rr.average_delay_ms:.2f} ms average delay; Strict Priority delivered {strict.throughput_mbps:.3f} Mbps at {strict.average_delay_ms:.2f} ms.",
        f"Moderate packet loss is {moderate_loss_min:.2f}% to {moderate_loss_max:.2f}% (overflow drops / generated packets); end backlog is {moderate_backlog_min} to {moderate_backlog_max} packets. Backlog is not counted as packet loss.",
        f"High load: expected offered traffic is {expected_high:.3f} Mbps against a {cfg.link_rate_bps/1e6:.3f} Mbps link. {high_best.algorithm} had the highest measured throughput ({high_best.throughput_mbps:.3f} Mbps); {high_low_loss.algorithm} had the lowest measured packet loss ({high_low_loss.packet_loss_percent:.2f}%).",
        "Fairness is subscriber throughput equality, not proof that each traffic class meets a delay or loss target. These are results for the recorded seed and duration.",
        "The throughput values differ because each scheduler selects a different eligible packet sequence. Throughput is the successfully transmitted bytes multiplied by eight and divided by simulation duration; unused frame space, frame-boundary fit, and remaining backlog affect delivered totals.",
    ]

def replay_packet_transfers(events, scenario, scheduler, pause_seconds=3):
    """Briefly replay real transmission records from the completed scenario."""
    print(f"  Packet-transfer replay: {scenario} / {scheduler} (recorded simulator events)")
    started=time.perf_counter()
    if events:
        count=min(4,len(events))
        indices=sorted({round(i*(len(events)-1)/max(1,count-1)) for i in range(count)})
        for index in indices:
            event=events[index]
            print(f"    SS-{event['subscriber_id']:02} [{event['traffic_type'].upper()} queue] -- pkt {event['packet_id']} ({event['size_bytes']} B) --> BS | frame {event['frame']} | t={event['time_s']:.4f}s | queue {event['queue_before']}->{event['queue_after']}")
            time.sleep(.55)
    remaining=pause_seconds-(time.perf_counter()-started)
    if remaining>0: time.sleep(remaining)

def build_report(df, cfg, folder, duration):
    lines=["# WiMAX MAC Scheduling Performance — Week 4 Report", "",
           "## Project scope", "",
           "This report covers the work through Week 4: model/configuration, three test scenarios, collected measurements, graphs and initial result analysis. The program is a WiMAX-inspired MAC-level simulation. It is not a complete WiMAX implementation and has no PHY/OFDMA model.", "",
           "## Architecture", "", "![Simulation architecture](architecture.png)", "",
           "## Experiment setup", "",
           f"- Duration: {duration:g} second(s) per scenario; seed: {cfg.seed}; shared downlink: {cfg.link_rate_bps/1e6:g} Mbps; frame: {cfg.frame_duration_s*1000:g} ms.",
           f"- Queue limit: {cfg.queue_limit_packets_per_ss} packets per subscriber.",
           "- The same generated traffic trace is used for FIFO, Round Robin, Strict Priority, and Weighted Priority within each scenario.",
           "- Scenario load, users and configured expected offered load are shown below. The low/moderate/high scenarios change both user count and traffic multiplier, so they are combined load cases. Use the separate scaling/intensity runs from `run_experiments.py` to isolate one factor.", "",
           "| Scenario | Users | Traffic multiplier | Expected offered load (Mbps) |", "|---|---:|---:|---:|"]
    for name,users,mult in SCENARIOS:
        expected=cfg.expected_offered_mbps_per_subscriber*users*mult
        lines.append(f"| {name} | {users} | {mult:.2f} | {expected:.3f} |")
    lines += ["", "## Results", "",
              "Throughput is calculated from successfully delivered packet bits. Packet loss is queue overflow drops divided by generated packets; packets remaining at the simulation end are reported separately. Fairness measures equality of subscriber throughput and does not measure QoS satisfaction.", "",
              "| Scenario | Algorithm | Generated | Delivered | Dropped | Backlog | Offered Mbps | Throughput Mbps | Avg delay ms | Loss % | Fairness |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _,r in df.iterrows():
        lines.append(f"| {r.scenario} | {r.algorithm} | {int(r.generated_packets)} | {int(r.delivered_packets)} | {int(r.dropped_packets)} | {int(r.queued_at_end)} | {r.offered_load_mbps:.3f} | {r.throughput_mbps:.3f} | {r.average_delay_ms:.2f} | {r.packet_loss_percent:.2f} | {r.jain_fairness:.3f} |")
    lines += ["", "## Analysis", ""]
    lines += [f"- {item}" for item in analyze_results(df,cfg)]
    lines += ["", "The result table also reports remaining queue backlog separately from dropped packets. Review both when load exceeds link capacity.",
              "", "## Graphs", "", "The overview and each metric graph show all four algorithms with a consistent color and legend.", "",
              "![Four metric comparison overview](comparison_overview.png)", "",
              "### Delivered throughput", "", "![Throughput comparison](throughput_comparison.png)", "",
              "### Average packet delay", "", "![Delay comparison](delay_comparison.png)", "",
              "### Packet loss", "", "The grouped bars show all four schedulers; each bar is labeled with the exact percentage printed in the terminal and saved in `scenario_results.csv`. The companion `packet_loss_plot_data.csv` records the numerator, denominator, and plotted percentage for checking.", "", "![Packet loss comparison](packet_loss_comparison.png)", "",
              "### Subscriber fairness", "", "![Fairness comparison](fairness_comparison.png)", "",
              "## Week 4 completion and next step", "",
              "Week 4 is represented by three repeatable test scenarios and collected CSV, event logs, and separate PNG graphs. Next, validate longer runs and isolate subscriber count from traffic intensity before making broader conclusions. This report does not claim completion of Weeks 5–6.", "",
              "## Reproduction", "", "From PowerShell in the project directory:", "", "```powershell", ".\\venv\\Scripts\\Activate.ps1", "python main.py", "```", "",
              "The run configuration is saved as `configuration.json`; the complete scalar results are in `scenario_results.csv`."]
    (folder/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description="Run the Week 4 terminal simulation, compare schedulers, and create a report.")
    parser.add_argument("--interactive",action="store_true",help="Manually configure one run and inspect actual packet flows")
    parser.add_argument("--duration",type=float,default=3.0,help="Seconds simulated per scenario (default: 3)")
    parser.add_argument("--output",default="results/reports",help="Output folder root")
    parser.add_argument("--traffic-details",action="store_true",help="Print per-algorithm voice, video, and data counts and rates after the summary")
    parser.add_argument("--packet-flow-samples",type=int,default=1,help="Packet examples per outcome and scheduler in the terminal (default: 1; 0 disables examples)")
    args=parser.parse_args()
    if args.interactive:
        manual_simulation()
        return
    if args.duration<=0: parser.error("--duration must be positive")
    if args.packet_flow_samples<0: parser.error("--packet-flow-samples cannot be negative")
    out=Path(args.output)/datetime.now().strftime("%Y%m%d_%H%M%S");out.mkdir(parents=True,exist_ok=True)
    rows=[]; defaults=SimulationConfig(duration_s=args.duration,seed=2026)
    base_load=defaults.expected_offered_mbps_per_subscriber
    print("\nSimulation notes:")
    print("  Traffic intensity multiplies each configured packet arrival rate; packet sizes stay the same.")
    print("  0.50 = half the default rates, 1.00 = defaults, and 1.50 = 50% above defaults.")
    print(f"  Default expected offered load is {base_load:.4f} Mbps per subscriber; total expected load = users x intensity x {base_load:.4f} Mbps.")
    print(f"  Default packet sizes: voice {defaults.traffic.voice_size_bytes} B, video {defaults.traffic.video_size_bytes} B, data {defaults.traffic.data_size_bytes} B.")
    print("  Throughput = successfully delivered bytes x 8 / simulation seconds; it uses the transmitted-byte totals shown below, not generated bytes.")
    print("  Packet loss = queue overflow drops / generated packets. End-of-run queued packets are backlog, not packet loss.")
    print("  Scheduler choice changes which queued packet sizes/classes use frame capacity: FIFO oldest-first, Round Robin rotates subscribers, Strict Priority serves voice > video > data, and Weighted Priority uses 5:3:1 class weights.")
    print(f"  Link capacity is {defaults.link_rate_bps/1e6:.1f} Mbps. When offered traffic exceeds it, the difference becomes queue backlog or overflow drops.")
    for scenario,users,mult in SCENARIOS:
        cfg=SimulationConfig(num_subscribers=users,duration_s=args.duration,seed=2026,traffic_intensity=mult)
        trace=generate_trace(cfg)
        print(f"\n{scenario}: subscribers={users}, intensity={mult:.2f}, expected load={cfg.expected_offered_mbps_per_subscriber*users:.3f} Mbps")
        scenario_results=[]
        scenario_flows=[]
        for factory in SCHEDULERS:
            scheduler=factory(cfg.weighted_priorities) if factory is WeightedPriorityScheduler else factory()
            result,bs=run_simulation(cfg,scheduler,trace)
            row={k:v for k,v in result.items() if not isinstance(v,(dict,list))};row["scenario"]=scenario;row["traffic_multiplier"]=mult;rows.append(row)
            stem=f"{scenario.lower().replace(' ','_')}_{scheduler.name.lower().replace(' ','_')}"
            pd.DataFrame(bs.transmission_log).to_csv(out/f"{stem}_transmissions.csv",index=False)
            pd.DataFrame(bs.drop_log).to_csv(out/f"{stem}_drops.csv",index=False)
            records=packet_flow_records(bs)
            pd.DataFrame(records).to_csv(out/f"{stem}_packet_flow.csv",index=False)
            pd.DataFrame(result["per_subscriber"]).to_csv(out/f"{stem}_subscribers.csv",index=False)
            pd.DataFrame(result["per_traffic_class"]).to_csv(out/f"{stem}_traffic_classes.csv",index=False)
            scenario_results.append(result);scenario_flows.append((scheduler.name,records))
        print("\n  Scheduler comparison:")
        headers=["Algorithm","Throughput Mbps","Bytes sent","Delay ms","Loss %","Fairness"]
        table_rows=[[r["algorithm"],f"{r['throughput_mbps']:.3f}",f"{r['delivered_bytes']:,}",
                     f"{r['average_delay_ms']:.2f}",f"{r['packet_loss_percent']:.2f}",f"{r['jain_fairness']:.3f}"] for r in scenario_results]
        print_table(headers,table_rows,[18,16,12,10,9,9])
        print("\n  Payload bytes (generated trace is shared; sent bytes vary by scheduler):")
        headers=["Class","Gen pkts","Gen bytes","FIFO tx B","RR tx B","Strict tx B","Weighted tx B"]
        table_rows=[]
        for kind in ("voice","video","data"):
            class_rows=[next(t for t in r["per_traffic_class"] if t["traffic_type"]==kind) for r in scenario_results]
            common=class_rows[0]
            table_rows.append([kind,f"{common['generated_packets']:,}",f"{common['generated_bytes']:,}"]+
                              [f"{t['transmitted_bytes']:,}" for t in class_rows])
        print_table(headers,table_rows,[8,9,12,11,10,12,14])
        print("\n  Packet flow (recorded arrivals, queue outcomes, and transmissions):")
        if args.packet_flow_samples:
            for scheduler_name,records in scenario_flows:
                print(f"    {scheduler_name}:")
                print_packet_flow(records,args.packet_flow_samples)
                transmitted=next((record for record in records if record["outcome"]=="transmitted"),None)
                if transmitted:
                    animate_terminal_packet(transmitted,scheduler_name)
        else:
            print("    Terminal samples disabled; complete packet-flow CSVs are still saved for each scheduler.")
        if args.traffic_details:
            print("\n  Offered traffic (common to all schedulers):")
            print("    Class    Generated packets    Offered Mbps")
            for traffic in scenario_results[0]["per_traffic_class"]:
                print(f"    {traffic['traffic_type']:6}    {traffic['generated_packets']:17}    {traffic['offered_load_mbps']:12.3f}")
            print("\n  Detailed traffic by scheduler:")
            for result in scenario_results:
                print(f"    {result['algorithm']}:")
                for traffic in result["per_traffic_class"]:
                    print(f"      {traffic['traffic_type']:6} generated={traffic['generated_packets']:5}  transmitted={traffic['transmitted_packets']:5}  dropped={traffic['dropped_packets']:4}  offered={traffic['offered_load_mbps']:.3f} Mbps  delivered={traffic['throughput_mbps']:.3f} Mbps")
        if scenario != SCENARIOS[-1][0]:
            print("\n  Analyzing next traffic load...\n")
            time.sleep(3)
    df=pd.DataFrame(rows);df.to_csv(out/"scenario_results.csv",index=False)
    df[["scenario","algorithm","generated_packets","dropped_packets","packet_loss_percent"]].to_csv(out/"packet_loss_plot_data.csv",index=False)
    manifest={"duration_s":args.duration,"seed":2026,"link_rate_bps":defaults.link_rate_bps,"frame_duration_s":defaults.frame_duration_s,
        "queue_limit_packets_per_ss":defaults.queue_limit_packets_per_ss,"traffic_defaults":vars(defaults.traffic),
        "scenarios":[{"name":n,"subscribers":u,"traffic_multiplier":m} for n,u,m in SCENARIOS],"algorithms":[f().name for f in SCHEDULERS]}
    (out/"configuration.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("\nAnalysis:")
    for item in analyze_results(df,defaults): print(f"  - {item}")
    architecture_image(out/"architecture.png");metric_charts(df,out);build_report(df,defaults,out,args.duration)
    print(f"\nReport: {out.resolve()}\\report.md")
    print(f"Graphs and architecture image saved in: {out.resolve()}")
    print("  architecture.png, comparison_overview.png, throughput_comparison.png, delay_comparison.png, packet_loss_comparison.png, fairness_comparison.png")

if __name__=="__main__": main()
