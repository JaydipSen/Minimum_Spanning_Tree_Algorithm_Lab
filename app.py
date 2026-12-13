import random
import time
import math
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="CloudSched | Intelligent Workload Scheduler", page_icon="☁️", layout="wide")

st.title("☁️ CloudSched: Intelligent Cloud Workload Scheduling")
st.caption("Compare classic scheduling heuristics with a Genetic Algorithm for heterogeneous virtual machines.")

with st.expander("Problem and practical use case", expanded=False):
    st.markdown("""
    **Scenario:** an organization must schedule independent compute jobs across virtual machines with different CPU speeds,
    memory capacities, power profiles and hourly costs. The scheduler must balance completion time, energy, deadline performance
    and load distribution.

    **Algorithms:** First-Come First-Served (FCFS), Round Robin, Min-Min and a Genetic Algorithm (GA).
    The GA searches jointly over job execution order and VM assignment. It uses tournament selection, order crossover,
    assignment crossover, mutation and elitism. This is a heuristic optimizer, not a proof of global optimality.
    """)

def sample_jobs():
    rows = [
        ("J01", 18000, 4, 18), ("J02", 42000, 8, 45), ("J03", 12000, 2, 20),
        ("J04", 65000, 16, 65), ("J05", 26000, 4, 35), ("J06", 9000, 2, 18),
        ("J07", 51000, 12, 55), ("J08", 30000, 8, 40), ("J09", 15000, 4, 28),
        ("J10", 72000, 16, 80), ("J11", 22000, 6, 32), ("J12", 38000, 8, 48),
    ]
    return pd.DataFrame(rows, columns=["Job", "MI", "Memory_GB", "Deadline_min"])

def sample_vms():
    rows = [
        ("VM-A", 3000, 32, 180, 0.08), ("VM-B", 5200, 64, 260, 0.13),
        ("VM-C", 2200, 16, 120, 0.05), ("VM-D", 4000, 48, 210, 0.10),
    ]
    return pd.DataFrame(rows, columns=["VM", "MIPS", "Memory_GB", "Power_W", "Cost_per_min"])

left, right = st.columns([1, 1])
with left:
    st.subheader("1. Configure compute jobs")
    jobs = st.data_editor(sample_jobs(), num_rows="dynamic", use_container_width=True, key="jobs_editor")
with right:
    st.subheader("2. Configure virtual machines")
    vms = st.data_editor(sample_vms(), num_rows="dynamic", use_container_width=True, key="vms_editor")

st.subheader("3. Optimization preferences")
c1, c2, c3, c4 = st.columns(4)
with c1:
    w_time = st.slider("Makespan importance", 0.0, 1.0, 0.45, 0.05)
with c2:
    w_energy = st.slider("Energy importance", 0.0, 1.0, 0.20, 0.05)
with c3:
    w_deadline = st.slider("Deadline importance", 0.0, 1.0, 0.25, 0.05)
with c4:
    w_balance = st.slider("Load balance importance", 0.0, 1.0, 0.10, 0.05)

c5, c6, c7 = st.columns(3)
with c5:
    population_size = st.select_slider("GA population", options=[20, 30, 40, 60, 80], value=40)
with c6:
    generations = st.select_slider("GA generations", options=[30, 50, 80, 120, 180], value=80)
with c7:
    mutation_rate = st.slider("Mutation probability", 0.02, 0.50, 0.15, 0.01)

def validate_inputs(jobs_df, vms_df):
    required_j = ["Job", "MI", "Memory_GB", "Deadline_min"]
    required_v = ["VM", "MIPS", "Memory_GB", "Power_W", "Cost_per_min"]
    if jobs_df.empty or vms_df.empty:
        raise ValueError("Add at least one job and one virtual machine.")
    if any(x not in jobs_df.columns for x in required_j) or any(x not in vms_df.columns for x in required_v):
        raise ValueError("The job or VM table is missing required columns.")
    for col in required_j[1:]:
        jobs_df[col] = pd.to_numeric(jobs_df[col], errors="raise")
    for col in required_v[1:]:
        vms_df[col] = pd.to_numeric(vms_df[col], errors="raise")
    if (jobs_df[["MI", "Memory_GB", "Deadline_min"]] <= 0).any().any():
        raise ValueError("Job MI, memory and deadline values must be positive.")
    if (vms_df[["MIPS", "Memory_GB", "Power_W", "Cost_per_min"]] <= 0).any().any():
        raise ValueError("VM capacities, power and cost must be positive.")
    if jobs_df["Job"].astype(str).duplicated().any() or vms_df["VM"].astype(str).duplicated().any():
        raise ValueError("Job and VM names must be unique.")
    if not jobs_df["Job"].notna().all() or not vms_df["VM"].notna().all():
        raise ValueError("Job and VM names cannot be blank.")
    for _, job in jobs_df.iterrows():
        if not any(float(vm.Memory_GB) >= float(job.Memory_GB) for vm in vms_df.itertuples()):
            raise ValueError(f"No VM has enough memory for job {job['Job']}. Increase VM memory or reduce the job requirement.")

def simulate(order, assignment, jobs_df, vms_df):
    job_rows = jobs_df.reset_index(drop=True).to_dict("records")
    vm_rows = vms_df.reset_index(drop=True).to_dict("records")
    clocks = [0.0] * len(vm_rows)
    records = []
    for j in order:
        job = job_rows[j]
        vm_idx = int(assignment[j])
        vm = vm_rows[vm_idx]
        if float(job["Memory_GB"]) > float(vm["Memory_GB"]):
            return None
        start = clocks[vm_idx]
        duration = float(job["MI"]) / float(vm["MIPS"])
        finish = start + duration
        clocks[vm_idx] = finish
        records.append({
            "Job": str(job["Job"]), "VM": str(vm["VM"]), "Start_min": start,
            "Finish_min": finish, "Duration_min": duration,
            "Deadline_min": float(job["Deadline_min"]),
            "Tardiness_min": max(0.0, finish - float(job["Deadline_min"])),
            "Energy_Wh": float(vm["Power_W"]) * duration / 60.0,
            "Compute_Cost": float(vm["Cost_per_min"]) * duration,
            "Memory_GB": float(job["Memory_GB"])
        })
    df = pd.DataFrame(records)
    makespan = max(clocks) if clocks else 0.0
    energy = df["Energy_Wh"].sum()
    tardiness = df["Tardiness_min"].sum()
    loads = [x / makespan if makespan else 0 for x in clocks]
    balance = (max(loads) - min(loads)) if loads else 0
    return {"schedule": df, "makespan": makespan, "energy": energy, "tardiness": tardiness,
            "balance": balance, "cost": df["Compute_Cost"].sum(), "clocks": clocks}

def normalized_weights(weights):
    total = sum(weights)
    return [x / total for x in weights] if total > 0 else [0.45, 0.20, 0.25, 0.10]

def score(result, refs, weights):
    if result is None:
        return float("inf")
    # Normalize each metric against a common scale so weights are interpretable.
    vals = [
        result["makespan"] / refs[0],
        result["energy"] / refs[1],
        result["tardiness"] / refs[2],
        result["balance"] / refs[3]
    ]
    return sum(w * v for w, v in zip(weights, vals))

def build_refs(jobs_df, vms_df):
    total_work = float(jobs_df["MI"].sum())
    fastest = float(vms_df["MIPS"].max())
    min_time = max(total_work / max(1, len(vms_df)) / fastest, 1.0)
    energy_ref = max(float(jobs_df["MI"].sum()) * float(vms_df["Power_W"].min()) /
                     max(float(vms_df["MIPS"].max()), 1) / 60, 1.0)
    deadline_ref = max(float(jobs_df["Deadline_min"].sum()), 1.0)
    return [max(min_time, 1.0), energy_ref, deadline_ref, 1.0]

def make_baselines(jobs_df, vms_df):
    n, m = len(jobs_df), len(vms_df)
    # FCFS: input order, assign each next job to VM with earliest projected finish among feasible VMs.
    def greedy_order(order, mode):
        clocks = [0.0] * m
        assignment = [0] * n
        for j in order:
            feasible = [k for k, vm in enumerate(vms_df.to_dict("records"))
                        if float(vm["Memory_GB"]) >= float(jobs_df.iloc[j]["Memory_GB"])]
            if mode == "round":
                chosen = min(feasible, key=lambda k: (sum(1 for x in assignment[:j] if x == k), k))
            elif mode == "minmin":
                chosen = min(feasible, key=lambda k: (clocks[k] + float(jobs_df.iloc[j]["MI"]) /
                               float(vms_df.iloc[k]["MIPS"]), k))
            else:
                chosen = min(feasible, key=lambda k: (clocks[k] + float(jobs_df.iloc[j]["MI"]) /
                               float(vms_df.iloc[k]["MIPS"]), k))
            assignment[j] = chosen
            clocks[chosen] += float(jobs_df.iloc[j]["MI"]) / float(vms_df.iloc[chosen]["MIPS"])
        return simulate(order, assignment, jobs_df, vms_df)
    fcfs = greedy_order(list(range(n)), "fcfs")
    rr_order = list(range(n))
    rr_assignment = [0] * n
    counts = [0] * m
    for j in rr_order:
        feasible = [k for k, vm in enumerate(vms_df.to_dict("records"))
                    if float(vm["Memory_GB"]) >= float(jobs_df.iloc[j]["Memory_GB"])]
        chosen = min(feasible, key=lambda k: (counts[k], k))
        rr_assignment[j] = chosen
        counts[chosen] += 1
    rr = simulate(rr_order, rr_assignment, jobs_df, vms_df)
    # Min-Min repeatedly selects the unscheduled job with the smallest earliest completion time.
    unscheduled = set(range(n))
    clocks = [0.0] * m
    minmin_assignment = [0] * n
    minmin_order = []
    while unscheduled:
        candidates = []
        for j in unscheduled:
            for k, vm in enumerate(vms_df.to_dict("records")):
                if float(vm["Memory_GB"]) >= float(jobs_df.iloc[j]["Memory_GB"]):
                    finish = clocks[k] + float(jobs_df.iloc[j]["MI"]) / float(vm["MIPS"])
                    candidates.append((finish, j, k))
        _, j, k = min(candidates)
        minmin_assignment[j] = k
        clocks[k] += float(jobs_df.iloc[j]["MI"]) / float(vms_df.iloc[k]["MIPS"])
        minmin_order.append(j)
        unscheduled.remove(j)
    minmin = simulate(minmin_order, minmin_assignment, jobs_df, vms_df)
    return {"FCFS": fcfs, "Round Robin": rr, "Min-Min": minmin}

def genetic_algorithm(jobs_df, vms_df, weights, pop_size, n_gen, mut_rate, seed=42):
    rng = random.Random(seed)
    n, m = len(jobs_df), len(vms_df)
    job_rows = jobs_df.reset_index(drop=True)
    vm_rows = vms_df.reset_index(drop=True)
    feasible = [[k for k in range(m) if vm_rows.iloc[k]["Memory_GB"] >= job_rows.iloc[j]["Memory_GB"]]
                for j in range(n)]
    refs = build_refs(jobs_df, vms_df)
    def repair(assign):
        return [a if a in feasible[j] else rng.choice(feasible[j]) for j, a in enumerate(assign)]
    def individual():
        order = list(range(n)); rng.shuffle(order)
        assignment = [rng.choice(feasible[j]) for j in range(n)]
        return (order, assignment)
    def evaluate(ind):
        return score(simulate(ind[0], ind[1], jobs_df, vms_df), refs, weights)
    def order_crossover(p1, p2):
        if n < 2: return p1[:]
        a, b = sorted(rng.sample(range(n), 2))
        child = [None] * n
        child[a:b+1] = p1[a:b+1]
        fill = [x for x in p2 if x not in child]
        pos = 0
        for i in range(n):
            if child[i] is None:
                child[i] = fill[pos]; pos += 1
        return child
    population = [individual() for _ in range(pop_size)]
    best_history = []
    best = None
    for _ in range(n_gen):
        ranked = sorted(population, key=evaluate)
        if best is None or evaluate(ranked[0]) < evaluate(best):
            best = (ranked[0][0][:], ranked[0][1][:])
        best_history.append(evaluate(best))
        next_pop = [best]
        while len(next_pop) < pop_size:
            def tournament():
                contenders = rng.sample(population, min(3, len(population)))
                return min(contenders, key=evaluate)
            p1, p2 = tournament(), tournament()
            child_order = order_crossover(p1[0], p2[0])
            child_assign = [p1[1][j] if rng.random() < 0.5 else p2[1][j] for j in range(n)]
            if rng.random() < mut_rate and n > 1:
                i, j = rng.sample(range(n), 2)
                child_order[i], child_order[j] = child_order[j], child_order[i]
            for j in range(n):
                if rng.random() < mut_rate:
                    child_assign[j] = rng.choice(feasible[j])
            next_pop.append((child_order, repair(child_assign)))
        population = next_pop
    final = min(population + [best], key=evaluate)
    return simulate(final[0], final[1], jobs_df, vms_df), best_history

if st.button("🚀 Run scheduling algorithms", type="primary", use_container_width=True):
    try:
        jobs_df = jobs.copy()
        vms_df = vms.copy()
        validate_inputs(jobs_df, vms_df)
        if not all(str(x).strip() for x in jobs_df["Job"]) or not all(str(x).strip() for x in vms_df["VM"]):
            raise ValueError("Job and VM names cannot be blank.")
        weights = normalized_weights([w_time, w_energy, w_deadline, w_balance])
        start_time = time.time()
        baselines = make_baselines(jobs_df, vms_df)
        ga_result, history = genetic_algorithm(jobs_df, vms_df, weights, population_size, generations, mutation_rate)
        results = {**baselines, "Genetic Algorithm": ga_result}
        elapsed = time.time() - start_time
        st.session_state["cloudsched_results"] = results
        st.session_state["cloudsched_history"] = history
        st.session_state["cloudsched_elapsed"] = elapsed
        st.session_state["cloudsched_jobs"] = jobs_df
        st.session_state["cloudsched_vms"] = vms_df
    except Exception as exc:
        st.error(f"Could not run the scheduler: {exc}")

if "cloudsched_results" in st.session_state:
    results = st.session_state["cloudsched_results"]
    history = st.session_state["cloudsched_history"]
    rows = []
    for name, r in results.items():
        rows.append({"Algorithm": name, "Makespan (min)": r["makespan"], "Energy (Wh)": r["energy"],
                     "Deadline tardiness (min)": r["tardiness"], "Load imbalance": r["balance"],
                     "Compute cost": r["cost"]})
    summary = pd.DataFrame(rows)
    st.divider()
    st.header("4. Scheduling results")
    best_name = min(results, key=lambda k: results[k]["makespan"])
    ga = results["Genetic Algorithm"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("GA makespan", f"{ga['makespan']:.2f} min")
    k2.metric("GA energy", f"{ga['energy']:.2f} Wh")
    k3.metric("GA deadline tardiness", f"{ga['tardiness']:.2f} min")
    k4.metric("Execution time", f"{st.session_state['cloudsched_elapsed']:.2f} s")
    st.subheader("Algorithm comparison")
    st.dataframe(summary.round(3), use_container_width=True)
    chart_metric = st.selectbox("Compare algorithms by", ["Makespan (min)", "Energy (Wh)", "Deadline tardiness (min)", "Load imbalance", "Compute cost"])
    fig = px.bar(summary, x="Algorithm", y=chart_metric, color="Algorithm", title=f"Algorithm comparison: {chart_metric}")
    st.plotly_chart(fig, use_container_width=True)
    st.subheader("Genetic Algorithm convergence")
    conv = pd.DataFrame({"Generation": range(1, len(history)+1), "Best fitness": history})
    st.line_chart(conv, x="Generation", y="Best fitness", use_container_width=True)
    selected = st.selectbox("Inspect schedule", list(results.keys()), index=list(results.keys()).index("Genetic Algorithm"))
    schedule = results[selected]["schedule"].sort_values(["VM", "Start_min"])
    st.subheader(f"{selected}: execution schedule")
    gantt = px.timeline(schedule, x_start="Start_min", x_end="Finish_min", y="VM", color="Job",
                        hover_data=["Duration_min", "Deadline_min", "Tardiness_min", "Memory_GB"],
                        title="VM execution timeline")
    gantt.update_yaxes(autorange="reversed")
    st.plotly_chart(gantt, use_container_width=True)
    st.dataframe(schedule.round(3), use_container_width=True)
    st.subheader("VM utilization")
    util_rows = []
    for vm in st.session_state["cloudsched_vms"].to_dict("records"):
        vm_jobs = schedule[schedule["VM"] == str(vm["VM"])]
        busy = vm_jobs["Duration_min"].sum()
        util_rows.append({"VM": vm["VM"], "Busy time (min)": busy,
                          "Utilization (%)": 100 * busy / max(results[selected]["makespan"], 1e-9)})
    util = pd.DataFrame(util_rows)
    st.plotly_chart(px.bar(util, x="VM", y="Utilization (%)", title="VM utilization"), use_container_width=True)
    st.download_button("Download selected schedule (CSV)", schedule.to_csv(index=False).encode("utf-8"),
                       file_name=f"cloudsched_{selected.lower().replace(' ', '_')}.csv", mime="text/csv")
    st.download_button("Download algorithm comparison (CSV)", summary.to_csv(index=False).encode("utf-8"),
                       file_name="cloudsched_algorithm_comparison.csv", mime="text/csv")
    st.caption("Modeling assumptions: independent non-preemptive jobs, all jobs available at time zero, one job at a time per VM, no communication or boot overhead, and memory must fit on the selected VM. Energy is estimated as VM power multiplied by execution duration. GA results are heuristic and may vary with random seed.")
else:
    st.info("Edit the sample jobs and VM specifications, then select **Run scheduling algorithms** to generate schedules and compare their performance.")

st.divider()
st.markdown("**Research extensions:** job precedence and DAG workflows, task communication costs, VM boot/switching overhead, cloud pricing tiers, carbon-aware scheduling, deadlines with release times, and multi-objective Pareto optimization.")
