import copy
from typing import Any

import pytest

from app.graph import Edge, Graph, Vertex
from app.helper import is_acyclic
from app.sugiyama import (
    _count_crossings,
    add_dummy_vertices,
    dfs_cycle_removal,
    longest_path_layer_assigment,
    group_edges_by_layers,
)

# ====================
# dfs cycle removal tests
# ====================


def test_edges_remain_the_same_when_graph_is_without_cycle() -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "E"}]},
        "B": {"next": [{"id": "C"}]},
        "C": {"next": [{"id": "D"}]},
    }
    graph = Graph(validated_data)
    before = {(e.head, e.tail, e.reversed) for e in graph.edges}
    dfs_cycle_removal(graph)
    after = {(e.head, e.tail, e.reversed) for e in graph.edges}
    assert before == after


def test_edge_reversal_in_graph_with_a_single_cycle() -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "E"}]},
        "B": {"next": [{"id": "C"}]},
        "C": {"next": [{"id": "A"}]},
    }
    graph = Graph(validated_data)
    dfs_cycle_removal(graph)
    reversed_edges = [e for e in graph.edges if e.reversed]
    assert len(reversed_edges) == 1
    assert is_acyclic(graph)
    assert reversed_edges[0].head in graph.vertices
    assert reversed_edges[0].tail in graph.vertices


def test_edge_reversal_in_graph_with_a_multiple_cycles() -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "E"}]},
        "B": {"next": [{"id": "C"}]},
        "C": {"next": [{"id": "A"}]},
        "D": {"next": [{"id": "F"}]},
        "F": {"next": [{"id": "G"}]},
        "G": {"next": [{"id": "D"}]},
    }
    graph = Graph(validated_data)
    dfs_cycle_removal(graph)
    reversed_edges = [e for e in graph.edges if e.reversed]
    assert len(reversed_edges) == 2
    assert is_acyclic(graph)
    assert all(
        (e.head in graph.vertices and e.tail in graph.vertices) for e in reversed_edges
    )


# ====================
# longest path layer assignment tests
# ====================


@pytest.mark.parametrize(
    "data, expected_layers",
    [
        ({"A": {}, "B": {}, "C": {}}, {"A": 1, "B": 1, "C": 1}),
        (
            {"A": {"next": [{"id": "B"}]}, "B": {"next": [{"id": "C"}]}},
            {"A": 1, "B": 2, "C": 3},
        ),
        (
            {
                "A": {"next": [{"id": "B"}, {"id": "D"}]},
                "B": {"next": [{"id": "C"}, {"id": "E"}]},
                "D": {"next": [{"id": "E"}]},
            },
            {"A": 1, "B": 2, "D": 2, "C": 3, "E": 3},
        ),
        (
            {
                "A": {"next": [{"id": "B"}, {"id": "E"}]},
                "B": {"next": [{"id": "C"}]},
                "C": {"next": [{"id": "D"}]},
                "E": {"next": [{"id": "D"}]},
            },
            {"A": 1, "B": 2, "E": 2, "C": 3, "D": 4},
        ),
        (
            {
                "B": {"next": [{"id": "C"}]},
                "A": {"next": [{"id": "B"}, {"id": "F"}]},
                "F": {"next": [{"id": "D"}]},
                "C": {"next": [{"id": "D"}]},
            },
            {"A": 1, "B": 2, "F": 2, "C": 3, "D": 4},
        ),
    ],
)
def test_each_vertex_gets_its_expected_layer(
    data: dict[str, Any], expected_layers: dict[str, int]
) -> None:
    graph = Graph(data)
    _ = longest_path_layer_assigment(graph)
    assert {v.vertex_id: v.layer for v in graph.vertices} == expected_layers


@pytest.mark.parametrize(
    "data, expected",
    [
        (
            {
                "A": {"next": [{"id": "B"}, {"id": "E"}]},
                "B": {"next": [{"id": "C"}]},
                "C": {"next": [{"id": "D"}]},
                "E": {"next": [{"id": "D"}]},
            },
            {"A": 1, "B": 2, "E": 2, "C": 3, "D": 4},
        ),
    ],
)
def test_longest_path_wins_over_a_shortcut_edge(
    data: dict[str, Any], expected: dict[str, int]
) -> None:
    graph = Graph(data)
    _ = longest_path_layer_assigment(graph)
    assert {v.vertex_id: v.layer for v in graph.vertices} == expected


@pytest.mark.parametrize(
    "data",
    [
        {"A": {}, "B": {}, "C": {}},
        {"A": {"next": [{"id": "B"}]}, "B": {"next": [{"id": "C"}]}},
        {
            "A": {"next": [{"id": "B"}, {"id": "D"}]},
            "B": {"next": [{"id": "C"}, {"id": "E"}]},
            "D": {"next": [{"id": "E"}]},
        },
        {
            "A": {"next": [{"id": "B"}, {"id": "E"}]},
            "B": {"next": [{"id": "C"}]},
            "C": {"next": [{"id": "D"}]},
            "E": {"next": [{"id": "D"}]},
        },
        {
            "B": {"next": [{"id": "C"}]},
            "A": {"next": [{"id": "B"}, {"id": "F"}]},
            "F": {"next": [{"id": "D"}]},
            "C": {"next": [{"id": "D"}]},
        },
    ],
)
def test_every_edge_goes_to_a_strictly_higher_layer(data: dict[str, Any]) -> None:
    graph = Graph(data)
    _ = longest_path_layer_assigment(graph)
    assert all(e.head.layer < e.tail.layer for e in graph.edges)


@pytest.mark.parametrize(
    "data",
    [
        {"A": {}, "B": {}, "C": {}},
        {"A": {"next": [{"id": "B"}]}, "B": {"next": [{"id": "C"}]}},
        {
            "A": {"next": [{"id": "B"}, {"id": "D"}]},
            "B": {"next": [{"id": "C"}, {"id": "E"}]},
            "D": {"next": [{"id": "E"}]},
        },
        {
            "A": {"next": [{"id": "B"}, {"id": "E"}]},
            "B": {"next": [{"id": "C"}]},
            "C": {"next": [{"id": "D"}]},
            "E": {"next": [{"id": "D"}]},
        },
        {
            "B": {"next": [{"id": "C"}]},
            "A": {"next": [{"id": "B"}, {"id": "F"}]},
            "F": {"next": [{"id": "D"}]},
            "C": {"next": [{"id": "D"}]},
        },
    ],
)
def test_source_vertices_are_on_the_first_layer(data: dict[str, Any]) -> None:
    graph = Graph(data)
    _ = longest_path_layer_assigment(graph)
    assert all(v.layer == 1 for v in graph.get_source_vertices())


# ====================
# add dummy vertices tests
# ====================


def test_dummies_on_different_long_edges_have_distinct_ids(
    graph: Graph,
) -> None:
    add_dummy_vertices(graph)
    created = graph.dummies
    surviving = [v for v in graph.vertices if v.is_dummy]
    assert len(created) == graph.dummy_count
    assert len(surviving) == graph.dummy_count
    assert {v.vertex_id for v in created} == {v.vertex_id for v in surviving}


def test_dummies_on_different_long_edges_inherit_correct_reversed_value() -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "C"}]},
        "B": {"next": [{"id": "C"}]},
        "D": {"next": [{"id": "E"}, {"id": "C"}]},
        "E": {"next": [{"id": "C"}]},
    }
    graph = Graph(validated_data)
    longest_path_layer_assigment(graph)

    # set A->C as reversed
    ac_edge = next(
        edge
        for edge in graph.edges
        if edge.head.vertex_id == "A" and edge.tail.vertex_id == "C"
    )
    ac_edge.reversed = True

    ac_edge = copy.copy(ac_edge)

    dc_edge = next(
        copy.copy(edge)
        for edge in graph.edges
        if edge.head.vertex_id == "D" and edge.tail.vertex_id == "C"
    )
    chains = {e: set(dummies) for e, dummies in add_dummy_vertices(graph).items()}

    def is_on_chain(edge: Edge, dummies: set[Vertex]) -> bool:
        return edge.head in dummies or edge.tail in dummies

    ac_chain = [e for e in graph.edges if is_on_chain(e, chains[ac_edge])]
    dc_chain = [e for e in graph.edges if is_on_chain(e, chains[dc_edge])]

    assert len(ac_chain) > 0
    assert len(dc_chain) > 0
    assert all(e.reversed for e in ac_chain)
    assert all(not e.reversed for e in dc_chain)


def test_dummies_on_one_long_edge_have_distinct_ids() -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "E"}]},
        "B": {"next": [{"id": "C"}]},
        "C": {"next": [{"id": "D"}]},
        "D": {"next": [{"id": "E"}]},
    }
    graph = Graph(validated_data)
    longest_path_layer_assigment(graph)
    add_dummy_vertices(graph)
    dummies = [v for v in graph.vertices if v.is_dummy]
    assert len(dummies) == 3
    assert dummies[0] != dummies[1]
    assert dummies[0] != dummies[2]
    assert dummies[1] != dummies[2]


def test_every_edge_endpoint_is_a_member_of_graph_vertices(graph: Graph) -> None:
    add_dummy_vertices(graph)

    def is_in_vertices(vertex: Vertex, vertices: list[Vertex]) -> bool:
        for v in vertices:
            if v is vertex:
                return True
        return False

    for e in graph.edges:
        assert is_in_vertices(e.head, graph.vertices)
        assert is_in_vertices(e.tail, graph.vertices)


def test_dummy_ids_are_the_same_on_every_run(graph: Graph) -> None:
    validated_data = {
        "A": {"next": [{"id": "B"}, {"id": "E"}]},
        "B": {"next": [{"id": "C"}]},
        "C": {"next": [{"id": "D"}]},
        "D": {"next": [{"id": "E"}]},
    }
    first_graph = Graph(validated_data)
    add_dummy_vertices(longest_path_layer_assigment(first_graph))
    second_graph = Graph(validated_data)
    add_dummy_vertices(longest_path_layer_assigment(second_graph))
    assert first_graph.dummies == second_graph.dummies
    assert len({v.vertex_id for v in first_graph.dummies}) == 3
    assert len({v.vertex_id for v in second_graph.dummies}) == 3
    assert first_graph.dummy_count == second_graph.dummy_count == 3


# =================
# test cross count
# =================


def test_crossing_count_responds_to_the_order_of_vertices() -> None:
    validated_data = {
        "A": {"next": [{"id": "C"}]},
        "B": {"next": [{"id": "C"}, {"id": "D"}]},
    }
    graph = Graph(validated_data)
    longest_path_layer_assigment(graph)

    order: dict[int, list[Vertex]] = {}
    for v in graph.vertices:
        order.setdefault(v.layer, []).append(v)
    edges_between = group_edges_by_layers(graph)
    cross_count = _count_crossings(edges_between, order)
    assert cross_count == 0
    order[1] = [order[1][1], order[1][0]]  # swap A, B pos to B, A
    cross_count = _count_crossings(edges_between, order)
    assert cross_count == 1
    order[1] = [order[1][1], order[1][0]]  # restor A, B pos
    order[2] = [order[2][1], order[2][0]]  # swap C, D pos to D, C
    cross_count = _count_crossings(edges_between, order)
    assert cross_count == 1
    order[1] = [order[1][1], order[1][0]]  # swap A, B pos to B, A
    cross_count = _count_crossings(edges_between, order)
    assert cross_count == 0


# def test_graph_without_edge_crossing_output_the_correct_count() -> None:
#     validated_data = {
#         "A": {"next": [{"id": "C"}]},
#         "B": {"next": [{"id": "C"}, {"id": "D"}]},
#     }
#     graph = Graph(validated_data)
#     longest_path_layer_assigment(graph)

#     order: dict[int, list[Vertex]] = {}
#     for v in graph.vertices:
#         order.setdefault(v.layer, []).append(v)
#     cross_count = _count_crossings(group_edges_by_layers(graph), order)
#     assert cross_count == 0
