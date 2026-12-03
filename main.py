import os
import tkinter as tk
from pathlib import Path

from app import graph, sugiyama, tikz_generator_app
from app.data import load_graph_data
from app.graph import Edge, Graph, Vertex
from app.tikz_generator import TikzCodeGenerator

# target = Path().cwd() / "json_examples" / "need_dummy.json"


validated_data = {
    "A": {"next": [{"id": "B"}, {"id": "E"}]},
    "B": {"next": [{"id": "C"}]},
    "C": {"next": [{"id": "D"}]},
    "D": {"next": [{"id": "E"}]},
}

g = Graph(validated_data)

sugiyama.longest_path_layer_assigment(g)
sugiyama.add_dummy_vertices(g)

for e in g.edges:
    print(e)
# """Start GUI"""
# root = tk.Tk()
# app = tikz_generator_app.TikzCodeGeneratorApp(root)

# root.minsize(500, 600)
# root.maxsize(800, 620)
# root.mainloop()
