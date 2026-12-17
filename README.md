# WiMAX MAC Scheduling Simulation

## What this project is

This is an educational Python simulation of a WiMAX-inspired base station serving multiple subscriber stations at the **MAC layer**. You can run it from the terminal for preset or manually configured experiments, or launch the local Streamlit dashboard to watch real packet flows animate across the network and compare scheduler outputs.

Each subscriber station generates **Voice**, **Video**, and **Data** packets using seeded Poisson arrival processes. The base station admits arriving packets into finite per-subscriber buffers (shared across the three traffic classes) and selects eligible head-of-line packets for transmission within fixed **5 ms MAC frames**.

The project compares **FCFS**, **Round Robin**, **Strict Priority**, and **Weighted Priority** using the exact same generated packet trace within each scenario, measuring delivered throughput, packet delay, queue-overflow packet loss, end-of-run backlog, link utilization, and subscriber fairness. It is an educational **MAC-level model** and does **not** simulate the PHY/OFDMA radio waveform or claim IEEE 802.16 compliance.

## Windows setup

Open PowerShell in the project folder (`d:\WMN project\WiMAX_MAC_Simulation`).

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

Core dependencies in `requirements.txt`: `numpy`, `pandas`, `matplotlib`, `streamlit`, and `plotly`.

If PowerShell script execution is restricted, run Python from `venv` directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the simulation

### Local interactive Streamlit dashboard

```powershell
.\venv\Scripts\python.exe -m streamlit run .\app.py
```

If `venv` is already activated, `python -m streamlit run .\app.py` works as well. Streamlit starts a local server (typically `http://localhost:8501`) and opens the dark-themed **WiMAX MAC Scheduling & Packet Flow Lab**.

#### Dashboard configuration & presets

- **Initial auto-run**: On startup, the dashboard runs three scenarios using the project defaults (`duration = 3.0 s`, `link capacity = 10.0 Mbps`, `queue limit = 210 packets/SS`, `seed = 2026`):
  - **Low load**: `5` subscribers, `0.50x` intensity
  - **Moderate load**: `10` subscribers, `1.00x` intensity
  - **High load**: `20` subscribers, `1.50x` intensity
- **▶ Run Reference Benchmark (`5/10/20 SS · Q=<size> · 3s`)**: Located right below the header alongside a **Reference queue size (pkts/SS)** input (default `100`). Executes the three-load benchmark using your chosen queue limit (`duration = 3.0 s`, `seed = 2026`), streams a live 4-scheduler side-by-side packet animation with real calculated metrics as each load runs, and switches the visualizer to **Compare All 4 Schedulers**.
- **⚙️ Simulation Setup & Traffic Levels** (expandable panel):
  - Edit or add rows in the traffic-levels table (`Traffic level`, `Subscribers`, `Intensity`, `Run`).
  - Adjust **Default SS (new rows)**, **Duration (seconds)**, **Link capacity (Mbps)**, **Queue / SS (packets)**, and **Random seed**.
  - Quick buttons: **▶ Run Custom Setup**, **🖥️ Reference Benchmark (Q=100)**, and **🔥 Overload Preset (Q=45)** (sets `queue_limit = 45` to produce heavy overflow drops).

#### Interactive WiMAX Packet-Flow Visualizer

Switch seamlessly between packets, traffic levels, and schedulers without rerunning the simulation:

- **Single Scheduler (6-Stage Journey)**: Animates an individual recorded packet across the MAC pipeline (`SUBSCRIBER STATION` → `TRAFFIC GENERATOR` → `PACKET ARRIVAL` → `SUBSCRIBER QUEUE` [Voice/Video/Data sub-queues] → `MAC SCHEDULER` → `FRAME TRANSMISSION` → `TRANSMISSION RESULT`):
  - **Transmitted**: Travels to the Base Station (`BS`), updates the MAC frame bit-usage bar, and highlights green with completion time and delay.
  - **Overflow drop**: Diverts into the red **Overflow Drop** dock at queue admission (`queue overflow`) and never enters scheduling/transmission (`N/A` for frame, TX time, and delay).
  - **Backlog at end**: Remains queued in its subscriber buffer (`amber`) when simulation time expires (`N/A` for TX fields, distinct from packet loss).
  - Includes a dynamic **Stage Explanation** ("What is happening?"), a 12-row **Live Packet Info** table, and a **Packet Event Timeline** distinguishing `Measured` log events from `Conceptual` visualization stages.
- **Compare All 4 Schedulers (Same Packet ID)**: Animates the exact same generated packet ID simultaneously across `FCFS`, `Round Robin`, `Strict Priority`, and `Weighted Priority` lanes, showing per-scheduler outcomes, delays, queue info, recorded decisions, and scenario metrics.
- **Controls**:
  - Browser-side playback: `Prev`, `Play`/`Pause`, `Next`, `Reset`, `Loop`, speed (`0.5x`, `1x`, `2x`), and clickable Stage `1`–`6` pills.
  - Packet selection: **Filter packets** (`All packets`, `Transmitted`, `Overflow drop`, `Backlog at end`, `Voice`, `Video`, `Data`, `Different outcomes across schedulers`), one-click sample buttons, **Select packet** dropdown, and **Browse trace position** slider (chronological index `0` to `N - 1` to scrub from light early traffic to late-run congestion).

#### Summary, charts & exports

- **Performance Summary**: 8 KPI cards (`Generated Packets`, `Transmitted Packets`, `Dropped Packets (Overflow)`, `Remaining Backlog`, `Average Packet Delay`, `Delivered Throughput`, `Packet Loss`, `Jain's Fairness Index`) plus Voice, Video, and Data breakdown cards.
- **Scheduler Comparison & Class Analytics** tabs:
  - **📊 Scenario Summary & Percentages**: Per-scheduler visual percentage bars (`Delivered %`, `Overflow Loss %`, `End Backlog %`, `Link Utilization %`), comparison metrics, shared-trace payload byte tables, and an optional collapsed raw terminal text view.
  - **📈 Metric Charts**: Grouped Plotly charts for throughput (with capacity line), delay, packet loss, and Jain fairness.
  - **📶 Voice, Video & Data**: Per-class delivered throughput chart and byte/packet/delay table.
  - **📋 Full Table** & **💾 Exports & Artifacts**: Complete metrics table and downloads (`comparison.html`, `packet_flow_all.csv`, `scheduler_comparison.csv`, `<scenario>_packet_flow.csv`). Every run saves outputs under `results/streamlit/<run-id>/`.

### Preset three-scenario comparison (terminal)

```powershell
.\venv\Scripts\python.exe .\main.py
```

Runs Low (`5 SS, 0.50x`), Moderate (`10 SS, 1.00x`), and High (`20 SS, 1.50x`) load cases (default `3.0 s`, `seed = 2026`). Prints summary tables, payload byte totals by traffic class, packet-flow samples, and an ASCII transmission animation per scheduler, saving CSVs, PNGs, and `report.md` under `results/reports/<run-id>/`.

Optional flags:

```powershell
.\venv\Scripts\python.exe .\main.py --duration 10
.\venv\Scripts\python.exe .\main.py --traffic-details
```

### Manually configure one run (terminal)

```powershell
.\venv\Scripts\python.exe .\main.py --interactive
```

Prompts for subscriber count (`5–50`), traffic intensity, duration, link capacity (Mbps), queue limit per subscriber, random seed, scheduler selection, and packet-flow sample count, saving CSVs, PNG graphs, and `configuration.json` under `results/manual/<run-id>/`.

## Traffic and configuration

All core simulation parameters live in `config.py`:

| Parameter | Default in `config.py` | Notes |
|---|---|---|
| `num_subscribers` | `10` | Preset runs override per scenario (`5`, `10`, `20`) |
| `duration_s` | `60.0` | `main.py` and `app.py` default to `3.0 s` for interactive speed |
| `frame_duration_s` | `0.005` (5 ms) | Fixed MAC scheduling frame (`50,000` bits/frame at `10 Mbps`) |
| `link_rate_bps` | `10,000,000` (10 Mbps) | Shared downlink capacity |
| `queue_limit_packets_per_ss` | `210` packets | Shared across Voice, Video, and Data per subscriber (`Q=100` in Reference Benchmark, `Q=45` in Overload Preset) |
| `seed` | `7` | Preset runs (`main.py` & `app.py`) use `seed = 2026` |
| `delay_threshold_ms` | `100.0` | Used for threshold exceedance & starvation metrics |
| `weighted_priorities` | `voice: 5, video: 3, data: 1` | Smooth weighted round-robin class weights |

Default per-subscriber traffic profile (`TrafficConfig` in `config.py`):

| Traffic class | Default rate per subscriber | Packet size | Priority |
|---|---:|---:|---:|
| Voice | 35 packets/second | 160 bytes | 3 (Highest) |
| Video | 80 packets/second | 1,200 bytes | 2 (Medium) |
| Data | 18 packets/second | 1,500 bytes | 1 (Standard) |

Traffic intensity scales each arrival rate while packet sizes stay constant. At intensity `1.00`, configured expected offered load is **1.0288 Mbps per subscriber**.

Arrivals follow seeded Poisson processes. The generator builds a trace with packet IDs, subscriber ID, traffic class, byte size, arrival timestamp, and priority. Packets arriving when a subscriber's shared buffer is at `queue_limit_packets_per_ss` are dropped (`queue overflow`). Packets still in queues when simulation ends are reported separately as **backlog**.

## How to read the metrics

- **Configured offered load**: Expected arrival rate multiplied by packet size, summed over users and classes.
- **Actual offered load**: Generated packet bytes in the seeded run divided by simulation duration.
- **Throughput**: Successfully transmitted bytes multiplied by 8 and divided by simulation duration.
- **Packet loss**: Queue-overflow drops divided by generated packets (`%`). End-of-run backlog is **not** counted as packet loss.
- **Delay**: Packet transmission completion time minus arrival time (`ms`).
- **Link utilization**: Delivered bits divided by (`link_rate_bps * duration_s`) (`%`).
- **Fairness**: Jain's fairness index across per-subscriber throughputs.

## Scheduling algorithms

- **FCFS**: Transmits the oldest eligible packet across all subscribers and traffic classes.
- **Round Robin**: Rotates transmission opportunities fairly across subscriber stations (`SS-00`, `SS-01`, ...).
- **Strict Priority**: Serves `voice` before `video` before `data`, breaking subscriber ties with round-robin rotation.
- **Weighted Priority**: Allocates class service using smooth weighted round robin (default weights `voice:video:data = 5:3:1`) with subscriber rotation inside each class.

## Separate experiment families

```powershell
.\venv\Scripts\python.exe .\run_experiments.py
```

Runs subscriber-scaling, traffic-intensity, and scheduler-comparison experiment families and saves CSVs and PNG graphs under `results/v2/<run-id>/` (supports `--quick` and `--duration`).

## Project files

| File | Role |
|---|---|
| `app.py` | Streamlit dark-themed dashboard, live 4-scheduler runner, KPIs, percentage breakdowns, charts, and exports |
| `.streamlit/config.toml` | Native dark navy/blue Streamlit theme configuration |
| `wimax_mac/flow_inspector.py` | Per-packet queue snapshot reconstruction, stage explanations, timelines, and terminal-style summary formatter |
| `wimax_mac/animation_component.py` | Self-contained HTML5/SVG/JS animated single-scheduler and 4-scheduler comparison components |
| `main.py` | Terminal preset comparisons, interactive prompts, ASCII animation, reports, and PNG graphs |
| `config.py` | Core simulation parameters and `TrafficConfig` defaults |
| `run_experiments.py` | Subscriber scaling, intensity, and algorithm experiment suite |
| `wimax_mac/traffic_generator.py` | Seeded Poisson voice/video/data packet trace generator |
| `wimax_mac/packet.py` | Immutable `Packet` dataclass |
| `wimax_mac/subscriber.py` | Per-subscriber class queues and counters |
| `wimax_mac/base_station.py` | Subscriber registry, admission control, and delivery accounting |
| `wimax_mac/schedulers.py` | FCFS, Round Robin, Strict Priority, and Weighted Priority schedulers |
| `wimax_mac/simulation.py` | Frame-based MAC simulator and event logs |
| `wimax_mac/metrics.py` | Network, subscriber, and traffic-class metrics |
| `tests/` | Unit tests for schedulers, simulation engine, and dashboard packet-flow logic |

## Tests

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Runs all 16 unit tests covering:
- Scheduler selection rules (`tests/test_schedulers.py`)
- Frame capacity, trace reproducibility, arrival/frame timing, overflow vs. backlog distinction, and byte/throughput accounting (`tests/test_simulation.py`)
- Per-packet journey reconstruction, Transmitted/Overflow drop/Backlog payload integrity, shared-packet 4-scheduler comparison, and scenario summary formatting (`tests/test_dashboard_flow.py`)

## Model limits

This project has no PHY, radio channel, fading, packet error/retransmission, uplink, propagation delay, handover, or standard-specific bandwidth request/grant signaling. Results describe this configured simulation and its random seed; they are not predictions for a commercial WiMAX network.
