from typing import Any

from app.graph import Vertex, Edge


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
