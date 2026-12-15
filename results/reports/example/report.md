# WiMAX MAC Scheduling Performance — Week 4 Report

## Project scope

This report covers the work through Week 4: model/configuration, three test scenarios, collected measurements, graphs and initial result analysis. The program is a WiMAX-inspired MAC-level simulation. It is not a complete WiMAX implementation and has no PHY/OFDMA model.

## Architecture

![Simulation architecture](architecture.png)

## Experiment setup

- Duration: 3 second(s) per scenario; seed: 2026; shared downlink: 10 Mbps; frame: 5 ms.
- Queue limit: 210 packets per subscriber.
- The same generated traffic trace is used for FIFO, Round Robin, Strict Priority, and Weighted Priority within each scenario.
- Scenario load, users and configured expected offered load are shown below. The low/moderate/high scenarios change both user count and traffic multiplier, so they are combined load cases. Use the separate scaling/intensity runs from `run_experiments.py` to isolate one factor.

| Scenario | Users | Traffic multiplier | Expected offered load (Mbps) |
|---|---:|---:|---:|
| Low load | 5 | 0.50 | 2.572 |
| Moderate load | 10 | 1.00 | 10.288 |
| High load | 20 | 1.50 | 30.864 |

## Results

Throughput is calculated from successfully delivered packet bits. Packet loss is queue overflow drops divided by generated packets; packets remaining at the simulation end are reported separately. Fairness measures equality of subscriber throughput and does not measure QoS satisfaction.

| Scenario | Algorithm | Generated | Delivered | Dropped | Backlog | Offered Mbps | Throughput Mbps | Avg delay ms | Loss % | Fairness |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Low load | FIFO | 1019 | 1019 | 0 | 0 | 2.647 | 2.647 | 1.05 | 0.00 | 0.985 |
| Low load | Round Robin | 1019 | 1019 | 0 | 0 | 2.647 | 2.647 | 1.05 | 0.00 | 0.985 |
| Low load | Strict Priority | 1019 | 1019 | 0 | 0 | 2.647 | 2.647 | 1.03 | 0.00 | 0.985 |
| Low load | Weighted Priority | 1019 | 1019 | 0 | 0 | 2.647 | 2.647 | 1.04 | 0.00 | 0.985 |
| Moderate load | FIFO | 3953 | 3695 | 0 | 258 | 10.123 | 9.256 | 144.13 | 0.00 | 0.996 |
| Moderate load | Round Robin | 3953 | 3703 | 0 | 250 | 10.123 | 9.282 | 138.50 | 0.00 | 1.000 |
| Moderate load | Strict Priority | 3953 | 3675 | 0 | 278 | 10.123 | 9.011 | 89.98 | 0.00 | 0.996 |
| Moderate load | Weighted Priority | 3953 | 3543 | 0 | 410 | 10.123 | 8.806 | 188.77 | 0.00 | 0.999 |
| High load | FIFO | 11854 | 5012 | 2650 | 4192 | 30.720 | 9.856 | 655.52 | 22.36 | 0.995 |
| High load | Round Robin | 11854 | 4974 | 2687 | 4193 | 30.720 | 9.811 | 641.66 | 22.67 | 0.999 |
| High load | Strict Priority | 11854 | 4879 | 2780 | 4195 | 30.720 | 9.090 | 525.56 | 23.45 | 1.000 |
| High load | Weighted Priority | 11854 | 4726 | 2933 | 4195 | 30.720 | 9.221 | 561.58 | 24.74 | 1.000 |

## Analysis

- Low load: each scheduler generated 1019 packets and delivered between 1019 and 1019; the largest overflow-drop count was 0.
- Moderate load: Round Robin delivered 9.282 Mbps at 138.50 ms average delay; Strict Priority delivered 9.011 Mbps at 89.98 ms.
- Moderate packet loss is 0.00% to 0.00% (overflow drops / generated packets); end backlog is 250 to 410 packets. Backlog is not counted as packet loss.
- High load: expected offered traffic is 30.864 Mbps against a 10.000 Mbps link. FIFO had the highest measured throughput (9.856 Mbps); FIFO had the lowest measured packet loss (22.36%).
- Fairness is subscriber throughput equality, not proof that each traffic class meets a delay or loss target. These are results for the recorded seed and duration.
- The throughput values differ because each scheduler selects a different eligible packet sequence. Throughput is the successfully transmitted bytes multiplied by eight and divided by simulation duration; unused frame space, frame-boundary fit, and remaining backlog affect delivered totals.

The result table also reports remaining queue backlog separately from dropped packets. Review both when load exceeds link capacity.

## Graphs

The overview and each metric graph show all four algorithms with a consistent color and legend.

![Four metric comparison overview](comparison_overview.png)

### Delivered throughput

![Throughput comparison](throughput_comparison.png)

### Average packet delay

![Delay comparison](delay_comparison.png)

### Packet loss

The grouped bars show all four schedulers; each bar is labeled with the exact percentage printed in the terminal and saved in `scenario_results.csv`. The companion `packet_loss_plot_data.csv` records the numerator, denominator, and plotted percentage for checking.

![Packet loss comparison](packet_loss_comparison.png)

### Subscriber fairness

![Fairness comparison](fairness_comparison.png)

## Week 4 completion and next step

Week 4 is represented by three repeatable test scenarios and collected CSV, event logs, and separate PNG graphs. Next, validate longer runs and isolate subscriber count from traffic intensity before making broader conclusions. This report does not claim completion of Weeks 5–6.

## Reproduction

From PowerShell in the project directory:

```powershell
.\venv\Scripts\Activate.ps1
python main.py
```

The run configuration is saved as `configuration.json`; the complete scalar results are in `scenario_results.csv`.
