# Minimum Spanning Tree Algorithm Lab

An interactive Streamlit application for constructing weighted undirected graphs, executing **Kruskal's** and **Prim's** minimum spanning tree algorithms, exploring their execution traces, and comparing their outputs through interactive visualizations.

## Features

- **Graph input:** predefined teaching examples, reproducible random connected graphs, or custom vertices and weighted edges.
- **Kruskal's algorithm:** edge sorting, cycle prevention, and Disjoint Set Union (Union-Find) with path compression and union by rank.
- **Prim's algorithm:** user-selected starting vertex and iterative expansion of the growing tree.
- **Interactive network diagrams:** original graph and MST-highlighted graph, with edge weights and vertex degrees.
- **Stepwise execution:** inspect the edges considered/selected and the evolving MST.
- **Analytics:** graph density, degree distribution, clustering coefficient, cycle rank, edge-weight histogram, MST edge contributions, and measured execution time.
- **Data exports:** download the input edge list and MST edge lists as CSV.
- **Adjacency matrix:** inspect the weighted adjacency matrix.

## Run locally

1. Install Python 3.10 or later.
2. Download or clone this repository.
3. Open a terminal in the project directory.
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Launch the application:

   ```bash
   streamlit run app.py
   ```

The application opens in your browser, normally at `http://localhost:8501`.

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and this `README.md` to a GitHub repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Select **Create app**, choose the repository and branch, and set the main file path to `app.py`.
4. Deploy.

## Entering a custom graph

Choose **Enter custom graph** in the sidebar.

- Vertices: enter comma-separated labels, for example `A,B,C,D,E`.
- Edges: enter one undirected edge per line using `vertex1,vertex2,weight`.

Example:

```text
A,B,4
A,C,2
B,C,1
B,D,5
C,D,8
C,E,10
D,E,2
```

Both endpoints must be listed in the vertex field. Self-loops are ignored. Duplicate undirected edges are consolidated by retaining the smallest weight.

## Understanding the results

A spanning tree on `V` vertices contains exactly `V - 1` edges. The total MST weight is the sum of those edge weights. Kruskal grows a forest by accepting the lightest edge that joins two different components. Prim grows one tree from a selected starting vertex by repeatedly adding the lightest edge crossing from the visited set to an unvisited vertex.

Different MST edge sets can be valid when edge weights are tied. Compare total weights and spanning-tree properties rather than expecting identical edge lists in every tied-weight case.

## Implementation notes

- The graph is undirected and weighted.
- Positive, zero, and negative weights are supported.
- The algorithms are run on the largest connected component if the entered graph is disconnected; the app warns that no spanning tree exists for the full disconnected graph. Connect the components to obtain an MST spanning every entered vertex.
- Kruskal uses Union-Find with path compression and union by rank.
- Prim's implementation prioritizes candidate edges by weight. It is designed for instructional clarity rather than maximum performance on very large graphs; a heap-based implementation can be substituted for production-scale workloads.
- Execution time is a single-run measurement and should be interpreted as indicative, not as a rigorous benchmark.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Streamlit application and algorithm implementations |
| `requirements.txt` | Python dependencies |
| `README.md` | Setup, usage, and deployment guide |
| `MST_Algorithm_Lab_User_Guide.docx` | Comprehensive functional and educational guide |

## Learning outcomes

Users can explain the MST problem, trace both algorithms, understand cycle prevention and cut-based edge selection, interpret algorithmic complexity, compare valid MSTs, and connect graph-theoretic results to network design problems such as communication, transportation, and infrastructure planning.

## License

Choose and add an appropriate license file before distributing or reusing the project. If no license is supplied, normal copyright restrictions apply.
