# WiMAX MAC Scheduling Simulation

## What this project is

This is a Python simulation of one WiMAX-inspired base station serving multiple subscriber stations. Run it from the terminal for preset or manually configured experiments, or open the local Streamlit dashboard to configure traffic levels and inspect packet flow visually. Each subscriber generates voice, video, and data packets. The base station admits packets to finite queues and selects eligible packets for transmission during fixed MAC frames.

The project compares FIFO, Round Robin, Strict Priority, and Weighted Priority using the same generated packet trace for each comparison. It measures delivered throughput, packet delay, queue overflow loss, remaining backlog, and subscriber fairness. It is an educational **MAC-level model**, not a complete WiMAX implementation; it does not simulate the PHY/OFDMA radio waveform or claim IEEE 802.16 compliance.

The current project work is scoped through Week 4: a configured simulation model, repeatable scenarios, collected data, graphs, and an initial report.

## Windows setup

Open PowerShell in the project folder. The dashboard runs locally on your computer and is opened in your browser.

### Create the virtual environment

Do this once if the `venv` folder does not already exist:

```powershell
py -m venv venv
```

### Activate it and install dependencies

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The requirements include NumPy, pandas, Matplotlib, Streamlit, and Plotly.

If PowerShell activation is unavailable, call the environment's Python directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the simulation

### Local visual dashboard

```powershell
.\venv\Scripts\python.exe -m streamlit run .\app.py
```

This command uses the project virtual environment, where Streamlit is installed. If you have activated `venv`, `python -m streamlit run .\app.py` works too. Streamlit prints a local address, usually `http://localhost:8501`, and opens the dashboard in your browser. Edit or add traffic levels and intensity multipliers, then select **Run comparison**. The dashboard always compares all four schedulers using the same packet arrivals for each level. The compact charts show throughput, delay, loss, and fairness side by side; the table includes packet counts, bytes sent, offered load, delay, loss, and backlog. Expand **Advanced settings** only when you need to change users, run duration, link capacity, queue size, or random seed. Each run saves the comparison CSV, a standalone interactive graph, configuration, and complete per-scheduler packet-flow CSVs under `results/streamlit/<run-id>/`.

The **Voice, video, and data** section charts delivered throughput by class and scheduler and lists generated/sent bytes, drops, and backlog. In **Packet flow replay**, choose a traffic level and packet from its generated trace. Use Plotly's **Play** control to animate that same packet across all schedulers: it travels to the base station if sent, stops at a drop, or remains queued. A table shows each scheduler's outcome and decision. Download the selected traffic level's packet outcomes for all four schedulers as CSV.

The app uses the same MAC simulation engine as the terminal commands below. Each web run saves an interactive comparison graph, scheduler and traffic-class CSV summaries, configuration, and full packet-flow CSVs locally. The graph and packet-flow tables can also be downloaded from the page.

### Preset three-scenario comparison

```powershell
python .\main.py
```

This runs low, moderate, and high load cases. Each case compares all four schedulers on a shared packet-arrival trace. The terminal prints summary tables, byte totals by traffic class, packet-flow samples with packet IDs/classes/sizes/timestamps/queue states, and a short ASCII animation of a real transmission for each scheduler. Full packet event records, transmission/drop logs, PNG graphs, and the Markdown report are saved in the printed `results/reports/<run-id>/` folder. Between cases, it prints “Analyzing next traffic load...” and pauses for three seconds.

Use a longer simulation duration with:

```powershell
python .\main.py --duration 10
```

Print more per-scheduler voice, video, and data details with:

```powershell
python .\main.py --traffic-details
```

### Manually configure one run and inspect packet flow

```powershell
python .\main.py --interactive
```

The program prompts for:

- Subscriber count (5-50)
- Traffic intensity multiplier
- Simulation duration
- Base station capacity in Mbps
- Queue limit in packets per subscriber
- Random seed
- Scheduler or schedulers to run
- Number of packet-flow examples to display for each outcome

For each selected scheduler, the terminal shows real packet events: arrival, queue admission, transmission, overflow drop, or packet still queued at the end. It also animates a transmitted packet and prints its ID, subscriber, class, payload size, arrival/transmit time, frame, delay, queue occupancy, and scheduler decision. All selected schedulers use the same generated trace, so their outcomes are comparable.

The manual run saves full packet-flow, transmission, drop, per-subscriber, per-traffic-class, and summary CSV files, PNG comparison graphs, and the run configuration under `results/manual/<run-id>/`. The terminal sample count only limits what it displays; the CSV contains the complete packet-flow record.

## Traffic and configuration

Defaults are in `config.py`:

| Traffic class | Default rate per subscriber | Packet size |
|---|---:|---:|
| Voice | 35 packets/second | 160 bytes |
| Video | 80 packets/second | 1,200 bytes |
| Data | 18 packets/second | 1,500 bytes |

Traffic intensity multiplies each arrival rate while packet sizes stay constant. For example, 0.50 means half the default rate and 1.50 means 50% above the default. At intensity 1.00, configured expected load is 1.0288 Mbps per subscriber.

The defaults are a 10 Mbps shared link, 5 ms MAC frames, a random seed of 7, and a **210 packet aggregate queue per subscriber**. Voice, video, and data share that subscriber buffer; it is not 210 packets per class. The preset comparison uses seed 2026 for repeatable output.

Arrivals follow seeded Poisson processes. The generator creates a packet trace with IDs, subscriber, class, size, arrival time, and priority. The simulator admits packets at their arrival times. A packet consumes its size in bits and must fit inside the remaining frame time and capacity. Overflow packets are drops. Packets left in queues when the simulation ends are backlog and are reported separately.

## How to read the metrics

- **Configured offered load:** expected rate multiplied by packet size, summed over users and classes.
- **Actual offered load:** generated packet bytes in this seeded run divided by its duration.
- **Throughput:** successfully transmitted bytes multiplied by eight and divided by simulation seconds. Generated or queued packets do not count as throughput.
- **Packet loss:** queue-overflow drops divided by generated packets. Backlog at the end is not packet loss.
- **Delay:** packet transmission completion time minus its arrival time.
- **Fairness:** Jain's index over subscriber throughput. Fairness indicates rate equality; it does not mean each traffic class meets delay or loss targets.

When offered load stays above link capacity, the queue can grow until it fills. The base station can then drop new packets. A larger queue can delay overflow but cannot increase the 10 Mbps service capacity.

## Scheduling algorithms

- **FIFO:** transmits the oldest eligible packet.
- **Round Robin:** rotates transmission opportunities among subscriber stations.
- **Strict Priority:** serves voice before video before data; rotating subscriber tie breaks are used within a priority.
- **Weighted Priority:** allocates class service using default weights voice:video:data = 5:3:1, with subscriber rotation inside the selected class.

Schedulers affect which packet classes receive service and which packets fit in each frame. Their total throughput and losses can differ, especially under overload.

## Preset reports and graphs

Each default run creates `results/reports/<run-id>/` containing:

- `report.md` with experiment settings, result table, analysis, and graph references.
- `architecture.png` showing the simulation flow.
- `comparison_overview.png`, a four-panel comparison of throughput, delay, packet loss, and fairness across all four schedulers.
- Separate `throughput_comparison.png`, `delay_comparison.png`, `packet_loss_comparison.png`, and `fairness_comparison.png` graphs.
- `scenario_results.csv` and `packet_loss_plot_data.csv`.
- Packet-flow, transmission, drop, subscriber, and traffic-class CSVs for each scenario and scheduler.
- `configuration.json` with seed and scenario settings.

The packet-loss graph labels bars with the exact percentages from the result table. A moderate-load loss of 0% can occur while queues still contain packets: those packets contribute to backlog, not overflow drops.

Preset cases are:

| Case | Subscribers | Intensity |
|---|---:|---:|
| Low load | 5 | 0.50 |
| Moderate load | 10 | 1.00 |
| High load | 20 | 1.50 |

These cases change both user count and intensity. They demonstrate combined load conditions. To isolate one factor at a time, run the experiment script.

## Separate experiment families

```powershell
python .\run_experiments.py
```

This runs subscriber scaling, traffic-intensity, and scheduler-comparison families and saves CSV and PNG results under `results/v2/<run-id>/`. Use `--quick` for a short run or `--duration 30` for longer scenarios.

## Project files

| File | Role |
|---|---|
| `main.py` | Preset comparisons, manual prompts, packet-flow display, reports, and graphs |
| `app.py` | Local Streamlit dashboard for manually configured traffic levels and packet-flow analysis |
| `config.py` | Simulation settings and default traffic profile |
| `run_experiments.py` | Subscriber scaling, intensity, and algorithm experiments |
| `wimax_mac/traffic_generator.py` | Reproducible voice/video/data packet arrivals |
| `wimax_mac/packet.py` | Packet data record |
| `wimax_mac/subscriber.py` | Per-subscriber class queues and counters |
| `wimax_mac/base_station.py` | Subscriber registration, admission, and delivery accounting |
| `wimax_mac/schedulers.py` | Four scheduling algorithms |
| `wimax_mac/simulation.py` | Trace generation, frame timing, packet transmission, event logs |
| `wimax_mac/metrics.py` | Network, subscriber, and traffic-class metrics |
| `tests/` | Scheduler and simulation checks |

## Tests

```powershell
python -m unittest discover -s tests -v
```

Tests cover scheduler selection, weighted class service, frame capacity, reproducible traces, packet arrival and frame timing, byte/throughput accounting, and the difference between queue drops and remaining backlog.

## Model limits

This project has no PHY, radio channel, fading, packet error/retransmission, uplink, propagation delay, handover, or standard-specific bandwidth request/grant signaling. Results describe this configured simulation and its seed; they are not predictions for a real WiMAX network.
