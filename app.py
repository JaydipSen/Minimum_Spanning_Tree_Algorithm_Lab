import time
import random
from collections import Counter

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Minimum Spanning Tree Algorithm Lab", page_icon="🌳", layout="wide")

st.title("🌳 Minimum Spanning Tree Algorithm Lab")
st.caption("An interactive laboratory for understanding, executing, and comparing Kruskal's and Prim's algorithms.")

st.markdown("""
A **minimum spanning tree (MST)** of a connected, undirected, weighted graph connects every vertex
without cycles while minimizing the sum of selected edge weights. This laboratory provides graph
construction, stepwise algorithm execution, visual explanations, and comparative analytics.
""")

# ------------------------- Algorithms -------------------------
def edge_key(edge):
    u, v, w = edge
    return (w, str(min(u, v)), str(max(u, v)))

class UnionFind:
    def __init__(self, nodes):
        self.parent = {n: n for n in nodes}
        self.rank = {n: 0 for n in nodes}
        self.find_calls = 0
        self.union_calls = 0

    def find(self, x):
        self.find_calls += 1
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a, b):
        self.union_calls += 1
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True

def kruskal_mst(G):
    nodes = list(G.nodes())
    edges = [(u, v, d["weight"]) for u, v, d in G.edges(data=True)]
    edges = sorted(edges, key=edge_key)
    uf = UnionFind(nodes)
    chosen, steps = [], []
    for idx, (u, v, w) in enumerate(edges, start=1):
        accepted = uf.union(u, v)
        if accepted:
            chosen.append((u, v, w))
            reason = "Accepted: joins two previously disconnected components."
        else:
            reason = "Rejected: would create a cycle."
        steps.append({
            "step": idx, "edge": f"{u} — {v}", "weight": w,
            "decision": "Selected" if accepted else "Rejected",
            "reason": reason, "chosen": chosen.copy()
        })
        if len(chosen) == max(0, len(nodes) - 1):
            break
    return chosen, steps, {"find_calls": uf.find_calls, "union_calls": uf.union_calls}

def prim_mst(G, start):
    if start not in G:
        raise ValueError("Starting vertex is not in the graph.")
    visited = {start}
    chosen, steps = [], []
    candidates = []
    for nbr, data in G[start].items():
        candidates.append((data["weight"], str(start), str(nbr), start, nbr))
    step_no = 0
    while len(visited) < len(G):
        candidates = [e for e in candidates if not (e[3] in visited and e[4] in visited)]
        candidates.sort(key=lambda x: (x[0], x[1], x[2]))
        if not candidates:
            break
        w, _, _, u, v = candidates.pop(0)
        step_no += 1
        if u in visited and v in visited:
            continue
        new_node = v if u in visited else u
        if new_node in visited:
            continue
        chosen.append((u, v, w))
        visited.add(new_node)
        steps.append({
            "step": step_no, "edge": f"{u} — {v}", "weight": w,
            "decision": "Selected",
            "reason": f"Accepted: adds vertex {new_node} to the growing tree.",
            "chosen": chosen.copy(), "visited": sorted(visited, key=str)
        })
        for nbr, data in G[new_node].items():
            if nbr not in visited:
                candidates.append((data["weight"], str(new_node), str(nbr), new_node, nbr))
    return chosen, steps, {"vertices_reached": len(visited)}

def graph_from_edges(nodes, edge_rows):
    G = nx.Graph()
    G.add_nodes_from(nodes)
    for u, v, w in edge_rows:
        if u == v:
            continue
        if G.has_edge(u, v):
            # Keep the lightest duplicate edge for a simple graph.
            G[u][v]["weight"] = min(G[u][v]["weight"], float(w))
        else:
            G.add_edge(u, v, weight=float(w))
    return G

def positions_for(G):
    return nx.spring_layout(G, seed=17, weight="weight", k=None, iterations=100)

def graph_figure(G, positions, mst_edges=None, title="Graph", show_labels=True):
    mst_pairs = {frozenset((u, v)) for u, v, _ in (mst_edges or [])}
    fig = go.Figure()
    # Draw non-MST edges first.
    for u, v, data in G.edges(data=True):
        x0, y0 = positions[u]
        x1, y1 = positions[v]
        selected = frozenset((u, v)) in mst_pairs
        color = "#e45756" if selected else "#aab2bd"
        width = 4 if selected else 1.5
        fig.add_trace(go.Scatter(
            x=[x0, x1, None], y=[y0, y1, None], mode="lines",
            line=dict(color=color, width=width),
            hoverinfo="text", text=[f"{u} — {v}: {data['weight']}", "", ""],
            showlegend=False
        ))
        mx, my = (x0+x1)/2, (y0+y1)/2
        fig.add_trace(go.Scatter(
            x=[mx], y=[my], mode="text", text=[f"{data['weight']:g}"],
            textposition="top center", textfont=dict(size=11, color="#333333"),
            hoverinfo="skip", showlegend=False
        ))
    node_x = [positions[n][0] for n in G.nodes()]
    node_y = [positions[n][1] for n in G.nodes()]
    degrees = dict(G.degree())
    fig.add_trace(go.Scatter(
        x=node_x, y=node_y, mode="markers+text" if show_labels else "markers",
        text=[str(n) for n in G.nodes()] if show_labels else None,
        textposition="middle center",
        marker=dict(size=[28 + 4*degrees[n] for n in G.nodes()],
                    color=[degrees[n] for n in G.nodes()],
                    colorscale="Blues", showscale=True,
                    colorbar=dict(title="Degree"), line=dict(width=1, color="white")),
        hovertext=[f"Vertex: {n}<br>Degree: {degrees[n]}" for n in G.nodes()],
        hoverinfo="text", showlegend=False
    ))
    fig.update_layout(title=title, height=570, margin=dict(l=10,r=10,t=55,b=10),
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      plot_bgcolor="white", paper_bgcolor="white")
    return fig

# ------------------------- Sidebar: graph input -------------------------
st.sidebar.header("1. Build or load a graph")
preset = st.sidebar.selectbox("Choose a graph", [
    "Teaching example (6 vertices)", "Weighted network (8 vertices)",
    "Sparse graph (7 vertices)", "Generate random graph", "Enter custom graph"
])

presets = {
    "Teaching example (6 vertices)": (
        list("ABCDEF"),
        [("A","B",4),("A","C",3),("B","C",1),("B","D",2),("C","D",4),
         ("C","E",5),("D","E",2),("D","F",7),("E","F",3)]
    ),
    "Weighted network (8 vertices)": (
        [f"V{i}" for i in range(1,9)],
        [("V1","V2",8),("V1","V3",3),("V2","V3",2),("V2","V4",6),
         ("V3","V4",4),("V3","V5",7),("V4","V5",1),("V4","V6",5),
         ("V5","V6",4),("V5","V7",9),("V6","V7",2),("V6","V8",8),
         ("V7","V8",3)]
    ),
    "Sparse graph (7 vertices)": (
        [f"N{i}" for i in range(1,8)],
        [("N1","N2",6),("N2","N3",2),("N3","N4",5),("N4","N5",1),
         ("N5","N6",4),("N6","N7",3),("N1","N7",9),("N2","N6",7)]
    )
}

if preset in presets:
    nodes, edge_rows = presets[preset]
elif preset == "Generate random graph":
    n = st.sidebar.slider("Number of vertices", 4, 18, 8)
    probability = st.sidebar.slider("Edge probability", 0.15, 0.85, 0.35, 0.05)
    seed = st.sidebar.number_input("Random seed", min_value=0, max_value=99999, value=21)
    rng = random.Random(int(seed))
    nodes = [f"V{i}" for i in range(1, n+1)]
    # Start with a random tree to guarantee connectivity, then add optional edges.
    edge_rows = []
    for i in range(1, n):
        j = rng.randrange(i)
        edge_rows.append((nodes[i], nodes[j], rng.randint(1, 20)))
    for i in range(n):
        for j in range(i+1, n):
            if rng.random() < probability and not any(
                {a,b} == {nodes[i],nodes[j]} for a,b,_ in edge_rows
            ):
                edge_rows.append((nodes[i], nodes[j], rng.randint(1, 20)))
else:
    st.sidebar.caption("Enter one undirected edge per row. Vertex labels are case-sensitive.")
    node_text = st.sidebar.text_input("Vertices (comma-separated)", "A,B,C,D,E")
    nodes = [x.strip() for x in node_text.split(",") if x.strip()]
    custom_text = st.sidebar.text_area(
        "Edges: vertex1, vertex2, weight",
        "A,B,4\nA,C,2\nB,C,1\nB,D,5\nC,D,8\nC,E,10\nD,E,2",
        height=190
    )
    edge_rows = []
    parse_errors = []
    for line_no, line in enumerate(custom_text.splitlines(), start=1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        try:
            if len(parts) != 3:
                raise ValueError("expected three comma-separated values")
            u, v, w = parts
            weight = float(w)
            if u not in nodes or v not in nodes:
                raise ValueError("both endpoints must be listed in Vertices")
            if u == v:
                raise ValueError("self-loops are not included")
            edge_rows.append((u, v, weight))
        except Exception as exc:
            parse_errors.append(f"Line {line_no}: {exc}")
    if parse_errors:
        st.sidebar.error("\n".join(parse_errors))

G = graph_from_edges(nodes, edge_rows)
if len(G) < 2 or G.number_of_edges() == 0:
    st.error("Please provide at least two vertices and one valid edge.")
    st.stop()

components = list(nx.connected_components(G))
if len(components) > 1:
    st.warning(f"The graph is disconnected ({len(components)} connected components). A spanning tree over all vertices does not exist. Connect the components or use a connected example.")
    st.info("The algorithms below operate on the selected connected component only when the graph is disconnected.")
    largest_component = max(components, key=len)
    H = G.subgraph(largest_component).copy()
else:
    H = G.copy()

# ------------------------- Controls and summary -------------------------
st.sidebar.header("2. Algorithm controls")
start_node = st.sidebar.selectbox("Prim's starting vertex", list(H.nodes()), index=0)
show_matrix = st.sidebar.checkbox("Show adjacency matrix", value=True)
st.sidebar.caption("Edge weights may be positive, zero, or negative. The graph is treated as undirected.")

kr_start = time.perf_counter()
k_edges, k_steps, k_ops = kruskal_mst(H)
kr_time = time.perf_counter() - kr_start
pr_start = time.perf_counter()
p_edges, p_steps, p_ops = prim_mst(H, start_node)
pr_time = time.perf_counter() - pr_start

k_cost = sum(w for _,_,w in k_edges)
p_cost = sum(w for _,_,w in p_edges)
mst_ok = len(k_edges) == len(H)-1 and len(p_edges) == len(H)-1

c1,c2,c3,c4 = st.columns(4)
c1.metric("Vertices", H.number_of_nodes())
c2.metric("Edges", H.number_of_edges())
c3.metric("Kruskal MST cost", f"{k_cost:g}" if mst_ok else "Not available")
c4.metric("Prim MST cost", f"{p_cost:g}" if mst_ok else "Not available")

if mst_ok and not np.isclose(k_cost, p_cost):
    st.error("The two computed MST costs differ. Please report this unexpected result.")
elif mst_ok:
    st.success("Both algorithms produce a spanning tree with the same minimum total weight.")

tabs = st.tabs(["🌐 Graph & MST", "🔍 Step-by-step", "📊 Analytics", "📋 Edge & matrix data", "ℹ️ Concepts"])

# ------------------------- Graph and MST -------------------------
with tabs[0]:
    st.subheader("Original weighted graph")
    pos = positions_for(H)
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(graph_figure(H, pos, [], "Input graph — all edges"), use_container_width=True)
    with col2:
        method = st.radio("Highlight MST generated by", ["Kruskal", "Prim"], horizontal=True, key="mst_method")
        chosen = k_edges if method == "Kruskal" else p_edges
        st.plotly_chart(graph_figure(H, pos, chosen, f"{method}'s minimum spanning tree"), use_container_width=True)
    chosen_df = pd.DataFrame(chosen, columns=["Vertex 1","Vertex 2","Weight"])
    st.subheader(f"{method}'s selected MST edges")
    st.dataframe(chosen_df, use_container_width=True, hide_index=True)
    st.write(f"**Total MST weight:** {sum(w for _,_,w in chosen):g}  |  **Edges in MST:** {len(chosen)} (expected: {len(H)-1})")

# ------------------------- Stepwise views -------------------------
with tabs[1]:
    st.subheader("Algorithm execution trace")
    algorithm = st.radio("Select algorithm", ["Kruskal", "Prim"], horizontal=True)
    steps = k_steps if algorithm == "Kruskal" else p_steps
    result_edges = k_edges if algorithm == "Kruskal" else p_edges
    if not steps:
        st.info("No execution steps are available.")
    else:
        step_index = st.slider("Execution step", 1, len(steps), len(steps))
        current = steps[step_index-1]
        st.markdown(f"**Step {current['step']} — {current['decision']} edge {current['edge']} (weight {current['weight']:g})**")
        st.info(current["reason"])
        st.plotly_chart(graph_figure(H, pos, current["chosen"], f"{algorithm}: selected edges after step {step_index}"), use_container_width=True)
        trace_df = pd.DataFrame([{k:v for k,v in s.items() if k not in ("chosen","visited")} for s in steps])
        st.dataframe(trace_df, use_container_width=True, hide_index=True)
        if algorithm == "Prim":
            st.caption("Prim's trace shows the edges added to the growing tree. The visited vertex set expands after each accepted edge.")
            st.write("**Vertices reached:**", ", ".join(map(str, current.get("visited", []))))
        else:
            st.caption("Kruskal considers edges in non-decreasing weight order. Rejected edges would form a cycle.")

# ------------------------- Analytics -------------------------
with tabs[2]:
    st.subheader("Graph structure")
    a,b,c,d = st.columns(4)
    a.metric("Density", f"{nx.density(H):.3f}")
    a2 = nx.average_clustering(H)
    b.metric("Average degree", f"{np.mean([deg for _,deg in H.degree()]):.2f}")
    c.metric("Average clustering", f"{a2:.3f}")
    d.metric("Connected", "Yes" if nx.is_connected(H) else "No")

    edge_df = pd.DataFrame([(u,v,data["weight"]) for u,v,data in H.edges(data=True)],
                           columns=["Source","Target","Weight"])
    fig_w = px.histogram(edge_df, x="Weight", nbins=min(15, max(5, len(edge_df))),
                         title="Distribution of edge weights", marginal="box")
    st.plotly_chart(fig_w, use_container_width=True)

    degree_df = pd.DataFrame({"Vertex":[str(n) for n in H.nodes()],
                              "Degree":[H.degree(n) for n in H.nodes()]})
    fig_d = px.bar(degree_df, x="Vertex", y="Degree", color="Degree",
                   title="Vertex degree distribution", text="Degree")
    st.plotly_chart(fig_d, use_container_width=True)

    if mst_ok:
        selected_df = pd.DataFrame([
            {"Edge":f"{u} — {v}", "Weight":w, "Algorithm":"Kruskal"} for u,v,w in k_edges
        ] + [
            {"Edge":f"{u} — {v}", "Weight":w, "Algorithm":"Prim"} for u,v,w in p_edges
        ])
        fig_cost = px.bar(selected_df, x="Edge", y="Weight", color="Algorithm",
                          barmode="group", title="MST edge-weight contributions")
        st.plotly_chart(fig_cost, use_container_width=True)

        compare = pd.DataFrame({
            "Algorithm":["Kruskal","Prim"],
            "Total MST weight":[k_cost,p_cost],
            "Execution time (ms)":[kr_time*1000,pr_time*1000],
            "Edges selected":[len(k_edges),len(p_edges)]
        })
        st.dataframe(compare, use_container_width=True, hide_index=True)
        fig_compare = px.bar(compare, x="Algorithm", y="Execution time (ms)",
                             color="Algorithm", title="Measured execution time (single run)")
        st.plotly_chart(fig_compare, use_container_width=True)
        st.caption("Execution times are illustrative measurements and can vary with machine load, graph size, and Python runtime overhead.")

    # Component and cycle-related diagnostics
    cycle_rank = H.number_of_edges() - H.number_of_nodes() + nx.number_connected_components(H)
    st.metric("Cycle rank (independent cycles)", cycle_rank)
    st.write("**Kruskal operations:**", k_ops)
    st.write("**Prim vertices reached:**", p_ops["vertices_reached"])

# ------------------------- Tables and matrix -------------------------
with tabs[3]:
    st.subheader("Input edge list")
    st.dataframe(edge_df if "edge_df" in locals() else pd.DataFrame(
        [(u,v,d["weight"]) for u,v,d in H.edges(data=True)],
        columns=["Vertex 1","Vertex 2","Weight"]), use_container_width=True, hide_index=True)
    if show_matrix:
        st.subheader("Weighted adjacency matrix")
        matrix = nx.to_pandas_adjacency(H, nodelist=list(H.nodes()), weight="weight", dtype=float)
        st.dataframe(matrix, use_container_width=True)
        st.caption("A zero indicates no edge or a zero-weight edge; consult the edge list to distinguish these cases.")

    st.subheader("Download results")
    if mst_ok:
        export = pd.DataFrame([
            {"Algorithm":"Kruskal","Vertex 1":u,"Vertex 2":v,"Weight":w} for u,v,w in k_edges
        ] + [
            {"Algorithm":"Prim","Vertex 1":u,"Vertex 2":v,"Weight":w} for u,v,w in p_edges
        ])
        st.download_button("⬇️ Download MST edge lists (CSV)", export.to_csv(index=False).encode("utf-8"),
                           file_name="mst_results.csv", mime="text/csv")
    all_edges = pd.DataFrame([(u,v,d["weight"]) for u,v,d in G.edges(data=True)],
                             columns=["Vertex 1","Vertex 2","Weight"])
    st.download_button("⬇️ Download input graph (CSV)", all_edges.to_csv(index=False).encode("utf-8"),
                       file_name="input_graph_edges.csv", mime="text/csv")

# ------------------------- Concepts -------------------------
with tabs[4]:
    st.subheader("What is a minimum spanning tree?")
    st.markdown(r"""
    For a connected, undirected graph \(G=(V,E)\) with edge weights, a spanning tree is a subset
    of edges that connects all vertices and contains no cycle. An MST is a spanning tree with the
    minimum possible sum of edge weights.

    **Key properties**
    - An MST contains exactly \\(|V|-1\\) edges.
    - An MST is connected and acyclic.
    - If all edge weights are distinct, the MST is unique.
    - With tied weights, multiple different MSTs may have the same minimum cost.

    **Kruskal's algorithm**
    1. Sort all edges in non-decreasing order of weight.
    2. Examine edges in that order.
    3. Add an edge if it connects two different components.
    4. Stop after selecting \\(|V|-1\\) edges.

    **Prim's algorithm**
    1. Start from an arbitrary vertex.
    2. Maintain a set of vertices already in the tree.
    3. Repeatedly add the minimum-weight edge connecting the tree to an unvisited vertex.
    4. Stop when all vertices have been included.

    **Complexity**
    - Kruskal: typically \\(O(E\\log E)\\), dominated by edge sorting.
    - Prim with a binary heap and adjacency lists: \\(O(E\\log V)\\).
    - This teaching implementation uses sorting for candidate selection in Prim, so its practical
      implementation complexity is higher than the heap-optimized version.
    """)
    st.subheader("Interpretation")
    st.write("The algorithms may choose different edges when equal-weight alternatives exist. The key correctness check is that each result spans all vertices, has no cycle, and achieves the same minimum total weight.")

st.divider()
st.caption("Minimum Spanning Tree Algorithm Lab | Built with Streamlit, NetworkX, Pandas, NumPy, and Plotly")
