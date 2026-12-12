import os
import tkinter as tk
from pathlib import Path

from app import sugiyama, tikz_generator_app
from app.data import load_graph_data
from app.graph import Edge, Graph, Vertex
from app.tikz_generator import TikzCodeGenerator

# target = Path().cwd() / "json_examples" / "need_dummy.json"


validated_data = {
    "A": {"next": [{"id": "B"}, {"id": "C"}]},
    "B": {"next": [{"id": "C"}]},
    "D": {"next": [{"id": "E"}, {"id": "C"}]},
    "E": {"next": [{"id": "C"}]},
    # "C": {"next": [{"id": "D"}]},
    # "D": {"next": [{"id": "E"}]},
    # "E": {"next": [{"id": "F"}]},
}

g = Graph(validated_data)
sugiyama.add_dummy_vertices(sugiyama.longest_path_layer_assigment(g))

# sugiyama.longest_path_layer_assigment(g)
# sugiyama.add_dummy_vertices(g)


# """Start GUI"""
# root = tk.Tk()
# app = tikz_generator_app.TikzCodeGeneratorApp(root)

# root.minsize(500, 600)
# root.maxsize(800, 620)
# root.mainloop()
