import os
import tkinter as tk
from pathlib import Path

from app import sugiyama, tikz_generator_app
from app.data import load_graph_data
from app.graph import Edge, Graph, Vertex
from app.tikz_generator import TikzCodeGenerator

# target = Path().cwd() / "json_examples" / "need_dummy.json"


validated_data = {
    "A": {"next": [{"id": "B"}, {"id": "E"}]},
    "B": {"next": [{"id": "C"}]},
    "C": {"next": [{"id": "A"}]},
}

g = Graph(validated_data)


def is_acyclic(graph: Graph) -> bool:
    def dfs(
        graph: Graph, src: Vertex, visited: set[Vertex], stacked: set[Vertex]
    ) -> bool:
        visited.add(src)
        stacked.add(src)
        try:
            for edge in graph.all_outgoing_edges(src):
                neighbour = edge.tail
                if neighbour in stacked:
                    return False
                if neighbour not in visited:  # noqa: SIM102
                    if not dfs(graph, edge.tail, visited, stacked):
                        return False

        finally:
            stacked.remove(src)
        return True

    stacked: set[Vertex] = set()
    visited: set[Vertex] = set()

    return all(
        dfs(graph, v, visited, stacked) for v in graph.vertices if v not in visited
    )


print(is_acyclic(g))
# sugiyama.longest_path_layer_assigment(g)
# sugiyama.add_dummy_vertices(g)


# """Start GUI"""
# root = tk.Tk()
# app = tikz_generator_app.TikzCodeGeneratorApp(root)

# root.minsize(500, 600)
# root.maxsize(800, 620)
# root.mainloop()
