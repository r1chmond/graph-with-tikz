import tempfile
from collections.abc import Generator

import pytest

from app.graph import Edge, Graph, Vertex
from app.sugiyama import longest_path_layer_assigment
from tests.seed import make_vertex


@pytest.fixture
def test_dir() -> Generator[tempfile.TemporaryDirectory, None, None]:
    tmp_dir = tempfile.TemporaryDirectory()
    yield tmp_dir
    try:
        tmp_dir.cleanup()
    except (PermissionError, OSError) as e:
        pytest.fail(f"failed to clean up temp dir {e}")


@pytest.fixture
def two_vertices() -> tuple[Vertex, Vertex]:
    first = make_vertex(
        "1",
        vertex_type="process",
        shape_fill="red",
        shape_color="blue",
        font_color="green",
        label="A",
        layer=1,
        position=(1, 1),
    )
    Vertex.reset_counter()
    second = make_vertex(
        "1",
        vertex_type="decision",
        shape_fill="yellow",
        shape_color="black",
        font_color="white",
        label="B",
        layer=2,
        position=(2, 2),
    )
    return first, second


@pytest.fixture(autouse=True)
def rvc() -> None:
    """
    rvc means reset vertex_id counter
    """
    Vertex.reset_counter()


@pytest.fixture
def graph() -> Graph:
    validated_data = {
        "A": {"next": [{"id": "D"}, {"id": "BC"}]},
        "AB": {"next": [{"id": "C"}, {"id": "E"}]},
        "D": {"next": [{"id": "AB"}, {"id": "BC"}]},
        "E": {"next": [{"id": "C"}]},
    }
    g = Graph(validated_data)
    return longest_path_layer_assigment(g)


@pytest.fixture
def order_edge() -> tuple[dict[int, list[Vertex]], list[Edge]]:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=1)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)
    g = make_vertex("G", layer=2)
    h = make_vertex("H", layer=2)

    order = {1: [a, b, c, d], 2: [e, f, g, h]}
    edges = [
        Edge(a, e),
        Edge(a, h),
        Edge(b, f),
        Edge(c, g),
        Edge(d, f),
    ]
    return (order, edges)
