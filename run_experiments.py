"""Reproducible subscriber scaling, intensity and scheduler experiments."""
import argparse, json
from datetime import datetime
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from config import SimulationConfig
from wimax_mac.simulation import generate_trace, run_simulation
from wimax_mac.schedulers import FIFOScheduler, RoundRobinScheduler, PriorityScheduler, WeightedPriorityScheduler

FACTORIES=[FIFOScheduler,RoundRobinScheduler,PriorityScheduler,WeightedPriorityScheduler]
def execute(config, factories=FACTORIES, scenario="run"):
    trace=generate_trace(config); rows=[]; bundles=[]
    for factory in factories:
        scheduler=factory(config.weighted_priorities) if factory is WeightedPriorityScheduler else factory()
        result,bs=run_simulation(config,scheduler,trace); result["scenario"]=scenario
        rows.append({k:v for k,v in result.items() if not isinstance(v,(list,dict))})
        bundles.append((result,bs))
    return rows,bundles

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--quick",action="store_true",help="Use short runs for a quick reproducibility check")
    ap.add_argument("--duration",type=float,default=2.0);ap.add_argument("--output",default="results/v2")
    args=ap.parse_args(); duration=0.4 if args.quick else args.duration
    out=Path(args.output)/datetime.now().strftime("%Y%m%d_%H%M%S");out.mkdir(parents=True,exist_ok=True)
    all_rows=[]
    scenarios=[("subscriber_scaling",[("users",n,1.0) for n in (5,10,20,30,40,50)]),
               ("traffic_intensity",[("intensity",10,x) for x in (.25,.5,.75,1.,1.25,1.5)]),
               ("scheduler_comparison",[("load",10,x) for x in (.5,1.,1.5)])]
    for experiment, cases in scenarios:
        rows=[]
        for label,value,mult in cases:
            users=int(value) if label=="users" else value
            intensity=1.0 if label=="users" else mult
            cfg=SimulationConfig(num_subscribers=users,duration_s=duration,seed=2026,traffic_intensity=intensity)
            case=f"{label}_{value:g}"
            rs,bundles=execute(cfg,scenario=case)
            for r,bs in bundles:
                r["experiment"]=experiment;rows.append({k:v for k,v in r.items() if not isinstance(v,(list,dict))});all_rows.append(rows[-1])
                stem=f"{experiment}_{case}_{r['algorithm'].replace(' ','_')}"
                pd.DataFrame(bs.transmission_log).to_csv(out/f"{stem}_transmissions.csv",index=False)
                pd.DataFrame(bs.drop_log).to_csv(out/f"{stem}_drops.csv",index=False)
                pd.DataFrame(r["per_subscriber"]).to_csv(out/f"{stem}_subscribers.csv",index=False)
                pd.DataFrame(r["per_traffic_class"]).to_csv(out/f"{stem}_traffic_classes.csv",index=False)
        df=pd.DataFrame(rows);df.to_csv(out/f"{experiment}.csv",index=False)
        xcol="subscribers" if experiment=="subscriber_scaling" else ("scenario" if experiment=="traffic_intensity" else "scenario")
        if experiment=="traffic_intensity": df["traffic_multiplier"]=df.scenario.str.split("_").str[-1].astype(float);xcol="traffic_multiplier"
        if experiment=="scheduler_comparison": xcol="scenario"
        metrics=[("offered_load_mbps","Offered load (Mbps)"),("throughput_mbps","Throughput (Mbps)"),("average_delay_ms","Average delay (ms)"),("packet_loss_percent","Packet loss (%)"),("jain_fairness","Jain fairness")]
        for col,title in metrics:
            fig,ax=plt.subplots(figsize=(8,4.5))
            if experiment=="scheduler_comparison":
                for algorithm,group in df.groupby("algorithm"): ax.plot(group[xcol],group[col],marker="o",label=algorithm)
                ax.legend()
            else:
                group=df.groupby(xcol,as_index=False)[col].mean();ax.plot(group[xcol],group[col],marker="o")
            ax.set(xlabel=xcol.replace("_"," ").title(),ylabel=title,title=f"{experiment.replace('_',' ').title()}: {title}");ax.grid(alpha=.25);fig.tight_layout();fig.savefig(out/f"{experiment}_{col}.png",dpi=150);plt.close(fig)
    pd.DataFrame(all_rows).to_csv(out/"all_experiments.csv",index=False)
    (out/"configuration.json").write_text(json.dumps({"duration_s":duration,"seed":2026,"capacity_mbps":10,"frame_duration_ms":5,"traffic_per_subscriber":{"voice_pps":35,"video_pps":80,"data_pps":18},"queue_limit_packets":100},indent=2),encoding="utf-8")
    (out/"experiment_manifest.json").write_text(json.dumps({"families":{"subscriber_scaling":{"subscribers":[5,10,20,30,40,50],"intensity":1.0},"traffic_intensity":{"subscribers":10,"multipliers":[.25,.5,.75,1.,1.25,1.5]},"scheduler_comparison":{"subscribers":10,"multipliers":[.5,1.,1.5],"algorithms":[f().name for f in FACTORIES]}},"duration_s":duration,"seed":2026,"capacity_mbps":10,"frame_duration_ms":5,"queue_limit_packets":100},indent=2),encoding="utf-8")
    (out/"summary.txt").write_text(f"Completed three experiment families. Rows: {len(all_rows)}. Results: {out.resolve()}\n",encoding="utf-8")
    print(f"Saved experiment CSVs, PNG graphs, logs and configuration to {out.resolve()}")
if __name__=="__main__": main()
