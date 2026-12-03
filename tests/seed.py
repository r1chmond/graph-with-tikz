from typing import Any

from app.graph import Vertex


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
