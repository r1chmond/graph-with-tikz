from itertools import pairwise, product
from random import Random
from typing import Any

from app.graph import Edge, Vertex


def make_vertex(vertex_id: str = "1", **overrides: Any) -> Vertex:
    fields: dict[str, Any] = {
        "label": "label",
        "layer": 0,
        "vertex_type": "process",
        "shape_fill": "white",
        "shape_color": "black",
        "font_color": "black",
        "position": (0, 0),
    }
    fields.update(**overrides)
    return Vertex(vertex_id, **fields)


def make_edge(
    head_v_id: str, tail_v_id: str, weight: int = 1, reversed: bool = False
) -> Edge:
    head = make_vertex(head_v_id)
    tail = make_vertex(tail_v_id)
    return Edge(head, tail, weight, reversed)


def random_layered_graph(
    graph_rng: Random, h_min: int = 3, h_max: int = 6, w_min: int = 2, w_max: int = 6
) -> tuple[dict[int, list[Vertex]], list[Edge]]:
    layers = graph_rng.randrange(h_min, h_max)
    id_count = 1
    order: dict[int, list[Vertex]] = {}
    for layer in range(1, layers + 1):
        vertices = []

        for _ in range(graph_rng.randrange(w_min, w_max)):
            vertices.append(make_vertex(f"{id_count}", layer=layer))
            id_count += 1
        order[layer] = vertices

    edges: list[Edge] = []
    for upper, lower in pairwise(order.values()):
        all_vertex_pairs = list(product(upper, lower))
        sampled_pairs = graph_rng.sample(
            all_vertex_pairs, k=graph_rng.randrange(1, len(all_vertex_pairs) + 1)
        )
        for u, v in sampled_pairs:
            edges.append(Edge(u, v))

    return (order, edges)
