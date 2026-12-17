import os
import tkinter as tk
from pathlib import Path

from app import sugiyama, tikz_generator_app
from app.data import load_graph_data
from app.graph import Edge, Graph, Vertex
from app.tikz_generator import TikzCodeGenerator
from tests.seed import make_vertex

# target = Path().cwd() / "json_examples" / "need_dummy.json"


# validated_data = {
#     "A": {"next": [{"id": "B"}, {"id": "C"}]},
#     "B": {"next": [{"id": "C"}]},
#     "D": {"next": [{"id": "E"}, {"id": "C"}]},
#     "E": {"next": [{"id": "C"}]},
# "C": {"next": [{"id": "D"}]},
# "D": {"next": [{"id": "E"}]},
# "E": {"next": [{"id": "F"}]},
# }

# g = Graph(validated_data)

# sugiyama.longest_path_layer_assigment(g)
# sugiyama.add_dummy_vertices(g)


# """Start GUI"""
# root = tk.Tk()
# app = tikz_generator_app.TikzCodeGeneratorApp(root)

# root.minsize(500, 600)
# root.maxsize(800, 620)
# root.mainloop()

a = make_vertex("A", layer=1)
b = make_vertex("B", layer=1)
c = make_vertex("C", layer=2)
d = make_vertex("D", layer=2)
e = make_vertex("E", layer=3)
f = make_vertex("F", layer=3)
edges = [Edge(a, d), Edge(b, c), Edge(c, e), Edge(d, f)]
order = {1: [a, b], 2: [c, d], 3: [e, f]}
res = sugiyama._cross_difference(
    c, d, sugiyama.parents(edges), sugiyama.children(edges), order
)
