import pytest

from app.graph import Vertex
from tests.seed import make_vertex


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
    vertex = make_vertex("1")
    with pytest.raises(
        AttributeError, match="property 'vertex_id' of 'Vertex' object has no setter"
    ):
        vertex.vertex_id = "2"  # type: ignore[misc]

    assert vertex.vertex_id == "1"
