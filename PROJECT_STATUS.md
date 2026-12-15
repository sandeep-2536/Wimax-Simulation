# Version 2 status

Implemented: seeded shared arrival traces; timestamp-eligible packet admission; finite per-subscriber queues with separate class queues; frame-bounded packet serialization; four schedulers; event, overflow, and queue logs; subscriber and class metrics; a terminal workflow with three named Week 4 load scenarios; separate experiment families; CSV, PNG, and Markdown report outputs; Windows setup documentation. Streamlit was removed at the user's direction.

Validation on 2026-11-19:
- 11 unit tests pass using the project virtual environment.
- `python run_experiments.py --quick` completed scaling, traffic-intensity, and scheduler-comparison families and produced outputs under `results/v2/`.
- The Streamlit version previously implemented is no longer part of the project or its dependency list.

The earlier source and results were preserved in `backups/v1_20261119_143949/` before the V2 edits. Scope remains an educational WiMAX-inspired MAC model, without a PHY layer or IEEE 802.16 compliance claim.
