# CloudSched – Intelligent Cloud Workload Scheduling

A practical Streamlit application for scheduling independent compute jobs across heterogeneous virtual machines.

## Features
- Editable job and VM datasets
- FCFS, Round Robin, Min-Min and Genetic Algorithm scheduling
- GA chromosome contains a job execution permutation and a VM assignment for each job
- Tournament selection, order crossover, assignment crossover, mutation and elitism
- Weighted objective combining makespan, energy, deadline tardiness and load imbalance
- Algorithm comparison, convergence plot, Gantt chart and VM utilization
- CSV exports

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements_cloudsched.txt
streamlit run cloudsched_app.py
```

## Streamlit Community Cloud
Place `cloudsched_app.py` and `requirements.txt` in the repository root. Copy the contents of `requirements_cloudsched.txt` into `requirements.txt`, then set the app's main file to `cloudsched_app.py`.

## Model assumptions
Jobs are independent, available at time zero, non-preemptive, and run one at a time per VM. A job must fit the VM's memory capacity. Execution time is MI/MIPS. Energy is estimated from VM power and execution duration. Communication, boot, network, and storage overheads are excluded. The GA is a metaheuristic and does not guarantee a global optimum.

## Suggested research extensions
DAG precedence constraints, release times, communication costs, VM startup overhead, cloud pricing tiers, carbon-aware scheduling, uncertainty, and Pareto multi-objective optimization.
