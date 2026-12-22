from typing import Any

import pytest

from app.graph import Edge, Graph, Vertex
from tests.seed import make_edge, make_vertex


class _EqualToAll:
    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = None  # type: ignore


def test_same_id_means_equal_even_if_every_other_field_differs(
    two_vertices: tuple[Vertex, Vertex],
) -> None:
    first, second = two_vertices
    assert first is not second
    assert first == second
    assert not first != second  # noqa: SIM202


def test_equal_vertices_have_the_same_hash(two_vertices: tuple[Vertex, Vertex]) -> None:
    first, second = two_vertices
    assert hash(first) == hash(second)


def test_vertex_is_not_equal_to_id_string() -> None:
    assert make_vertex("1") != "1"


def test_different_ids_are_not_equal() -> None:
    assert make_vertex("1") != make_vertex("2")


def test_comparison_with_other_types_is_deferred_to_the_other_operand() -> None:
    vertex = make_vertex("1")
    assert (vertex == _EqualToAll()) is True
    assert (_EqualToAll() == vertex) is True


def test_set_keeps_the_first_object_for_a_repeated_id(
    two_vertices: tuple[Vertex, Vertex],
) -> None:
    first, second = two_vertices
    vertices = {first}
    vertices.add(second)
    assert len(vertices) == 1
    assert next(iter(vertices)) == first
    assert second in vertices


def test_dict_keeps_the_first_key_object_but_takes_the_new_value(
    two_vertices: tuple[Vertex, Vertex],
) -> None:
    first, second = two_vertices
    vertices = {first: 1}
    vertices[second] = 2
    assert len(vertices) == 1
    assert next(iter(vertices)) == first
    assert vertices[first] == vertices[second] == 2


def test_vertex_id_reassign_raises_attribute_error() -> None:
    vertex = make_vertex("idx1")
    with pytest.raises(
        AttributeError, match="property 'id' of 'Vertex' object has no setter"
    ):
        vertex.id = 999  # type: ignore[misc]

    assert vertex.id == 1


# ================
# Edge tests
# ================


@pytest.mark.parametrize(
    "first, second",
    [
        ({"reversed": False, "weight": 1}, {"reversed": True, "weight": 1}),
        ({"reversed": False, "weight": 2}, {"reversed": False, "weight": 1}),
    ],
)
def test_edges_with_different_values_but_head_and_tail_reversed_are_same(
    first: dict[str, Any], second: dict[str, Any]
) -> None:
    first_edge = make_edge(head_v_id="1", tail_v_id="2", **first)
    Vertex.reset_counter()
    second_edge = make_edge(head_v_id="1", tail_v_id="2", **second)

    assert first_edge == second_edge
    assert hash(first_edge) == hash(second_edge)


def test_edges_with_different_heads_are_not_equal() -> None:
    first_edge = make_edge(head_v_id="1", tail_v_id="2")
    second_edge = Edge(make_vertex("3"), first_edge.tail)

    assert first_edge != second_edge


def test_edges_with_different_tails_are_not_equal() -> None:
    first_edge = make_edge(head_v_id="1", tail_v_id="3")
    second_edge = make_edge(head_v_id="1", tail_v_id="2")

    assert first_edge != second_edge


def test_edge_comparison_with_other_types_is_deferred_to_the_other_operand() -> None:
    edge = make_edge(head_v_id="1", tail_v_id="3")
    assert (edge == _EqualToAll()) is True
    assert (_EqualToAll() == edge) is True


def test_edge_set_keeps_the_first_object_for_a_repeated_id() -> None:
    first_edge = make_edge(head_v_id="1", tail_v_id="2")
    Vertex.reset_counter()
    second_edge = make_edge(head_v_id="1", tail_v_id="2")
    edges = {first_edge}
    edges.add(second_edge)
    assert len(edges) == 1
    assert next(iter(edges)) == first_edge
    assert second_edge in edges


def test_edge_dict_keeps_the_first_key_but_takes_the_new_value() -> None:
    first_edge = make_edge(head_v_id="1", tail_v_id="2")
    Vertex.reset_counter()
    second_edge = make_edge(head_v_id="1", tail_v_id="2")
    edges = {first_edge: 1}
    edges[second_edge] = 2

    assert len(edges) == 1
    assert next(iter(edges)) == first_edge
    assert edges[first_edge] == edges[second_edge] == 2


# ================
# Graph tests
# ================


def test_graph_creates_the_correct_number_of_vertices() -> None:
    validated_data = {
        "1": {"next": [{"id": "2"}, {"id": "4"}]},
        "2": {"next": [{"id": "3"}]},
    }
    graph = Graph(validated_data)

    assert len(graph.vertices) == 4


def test_graph_creates_the_correct_number_of_edges() -> None:
    validated_data = {
        "1": {"next": [{"id": "2"}, {"id": "4"}]},
        "2": {"next": [{"id": "3"}]},
    }
    graph = Graph(validated_data)

    assert len(graph.edges) == 3


def test_graph_vertices_and_edges_are_deterministic() -> None:
    validated_data = {
        "1": {"next": [{"id": "2"}, {"id": "4"}]},
        "2": {"next": [{"id": "3"}]},
    }
    first_graph = Graph(validated_data)
    Vertex.reset_counter()
    second_graph = Graph(validated_data)

    assert {v for v in first_graph.vertices} == {v for v in second_graph.vertices}
    assert {v for v in first_graph.edges} == {v for v in second_graph.edges}
