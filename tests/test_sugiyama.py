import copy
from math import factorial, prod
from pprint import pprint
from random import Random
from typing import Any
from unittest.mock import patch

import pytest

from app.graph import Edge, Graph, Vertex
from app.helper import is_acyclic
from app.sugiyama import (
    _adjacent_transposition,
    _barycenter_layer,
    _canonical_key,
    _count_crossings,
    _gap_delta,
    _init_orderings,
    _optimise_start,
    _swap_delta,
    _sweep,
    add_dummy_vertices,
    children,
    dfs_cycle_removal,
    group_edges_by_layers,
    longest_path_layer_assigment,
    parents,
)
from tests.seed import make_vertex, random_layered_graph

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
    assert {v.id_from_json: v.layer for v in graph.vertices} == expected_layers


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
    assert {v.id_from_json: v.layer for v in graph.vertices} == expected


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
    assert {v.id for v in created} == {v.id for v in surviving}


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
        if edge.head.id_from_json == "A" and edge.tail.id_from_json == "C"
    )
    ac_edge.reversed = True

    ac_edge = copy.copy(ac_edge)

    dc_edge = next(
        copy.copy(edge)
        for edge in graph.edges
        if edge.head.id_from_json == "D" and edge.tail.id_from_json == "C"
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
    Vertex.reset_counter()
    first_graph = Graph(validated_data)
    add_dummy_vertices(longest_path_layer_assigment(first_graph))
    Vertex.reset_counter()
    second_graph = Graph(validated_data)
    add_dummy_vertices(longest_path_layer_assigment(second_graph))
    assert first_graph.dummies == second_graph.dummies
    assert len({v.id for v in first_graph.dummies}) == len(
        {v.id for v in second_graph.dummies}
    )
    assert len({v.id_from_json for v in first_graph.dummies}) == len(
        {v.id_from_json for v in second_graph.dummies}
    )
    assert first_graph.dummy_count == second_graph.dummy_count == 3


# =================
# test vertex ordering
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
    edges_between = group_edges_by_layers(graph.edges)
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


def test_barycenter_reorders_vertices() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    ordering = {1: [a, b, c], 2: [d, e, f]}

    edges = [Edge(a, d), Edge(a, e), Edge(a, f), Edge(b, d), Edge(c, d)]

    fixed_layer = ordering[1]
    layer_to_reorder = ordering[2]
    reordered_list = _barycenter_layer(
        fixed_layer,
        layer_to_reorder,
        parents(edges),
    )  # fixed layer is the parent

    assert [v.id_from_json for v in reordered_list] == ["E", "F", "D"]
    fixed_layer = ordering[2]
    layer_to_reorder = ordering[1]

    reordered_list = _barycenter_layer(
        fixed_layer,
        layer_to_reorder,
        children(edges),
    )  # fixed layer is the children

    assert [v.id_from_json for v in reordered_list] == ["B", "C", "A"]


def test_barycenter_with_anchor_vertices() -> None:

    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=1)

    x = make_vertex("X", layer=2)
    y = make_vertex("Y", layer=2)
    z = make_vertex("Z", layer=2)
    w = make_vertex("W", layer=2)

    edges = [Edge(b, z), Edge(c, w), Edge(d, x)]

    fixed_layer = [a, b, c, d]
    to_reorder = [x, y, z, w]

    reordered_list = _barycenter_layer(fixed_layer, to_reorder, parents(edges))

    assert [v.id_from_json for v in reordered_list] == ["Z", "Y", "W", "X"]


def test_barycenter_with_tie_vertices() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    fixed_layer = [a, b, c]
    to_reorder = [d, f, e]

    edges = [Edge(a, f), Edge(a, e), Edge(b, f), Edge(b, e), Edge(c, d)]

    reordered_list = _barycenter_layer(fixed_layer, to_reorder, parents(edges))

    assert [v.id_from_json for v in reordered_list] == ["F", "E", "D"]


def test_barycenter_with_no_mutation() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    fixed_layer = [a, b, c]
    to_reorder = [d, f, e]

    edges = [
        Edge(a, f),
        Edge(a, e),
        Edge(a, d),
        Edge(b, f),
        Edge(b, e),
        Edge(b, d),
        Edge(c, d),
        Edge(c, e),
        Edge(c, f),
    ]

    reordered_list = _barycenter_layer(fixed_layer, to_reorder, parents(edges))

    assert [v.id_from_json for v in reordered_list] == ["D", "F", "E"]


def test_sweep_reorders_vertices_in_both_directions_reduces_crossings() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=1)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)
    g = make_vertex("G", layer=2)
    h = make_vertex("H", layer=2)

    order = {1: [a, b, c, d], 2: [e, f, g, h]}
    snapshot = {k: list(v) for k, v in order.items()}
    edges = [
        Edge(a, e),
        Edge(a, h),
        Edge(b, f),
        Edge(c, g),
        Edge(d, f),
    ]

    edges_between = group_edges_by_layers(edges)
    assert _count_crossings(edges_between, order) == 4
    neighbours_map = parents(edges)
    down_order = _sweep(order, neighbours_map, "down")
    assert set(down_order[2]) == set(order[2])
    assert order == snapshot
    assert down_order[1] is not order[1]
    assert [v.id_from_json for v in down_order[2]] == ["E", "H", "F", "G"]
    assert _count_crossings(edges_between, down_order) == 1

    order = down_order
    snapshot = {k: list(v) for k, v in order.items()}
    neighbours_map = children(edges)
    up_order = _sweep(order, neighbours_map, "up")
    assert set(up_order[1]) == set(order[1])
    assert order == snapshot
    assert up_order[2] is not order[2]
    assert [v.id_from_json for v in up_order[1]] == ["A", "B", "D", "C"]
    assert _count_crossings(edges_between, up_order) == 0


def test_sweep_on_an_empty_order() -> None:
    with pytest.raises(ValueError, match="Order cannot be empty"):
        _sweep({}, {}, "down")


def test_sweep_on_unknown_direction() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=1)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)
    g = make_vertex("G", layer=2)
    h = make_vertex("H", layer=2)

    order = {1: [a, b, c, d], 2: [e, f, g, h]}
    neighbours_map = {a: [e, h]}
    with pytest.raises(ValueError, match="Unknown direction"):
        _sweep(order, neighbours_map, "side")  # type: ignore


def test_sweep_is_stable_when_all_barycenters_tie() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    edges = [
        Edge(a, f),
        Edge(a, e),
        Edge(a, d),
        Edge(b, f),
        Edge(b, e),
        Edge(b, d),
        Edge(c, d),
        Edge(c, e),
        Edge(c, f),
    ]

    order = {1: [a, b, c], 2: [d, e, f]}
    neighbours_map = parents(edges)

    new_order = _sweep(order, neighbours_map, "down")
    assert new_order == order
    assert new_order is not order

    neighbours_map = children(edges)
    order = new_order
    new_order = _sweep(order, neighbours_map, "up")
    assert new_order == order
    assert new_order is not order


def test_optimise_start_produce_better_ordering() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=1)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)
    g = make_vertex("G", layer=2)
    h = make_vertex("H", layer=2)

    order = {1: [a, b, c, d], 2: [e, f, g, h]}
    snapshot = {k: list(v) for k, v in order.items()}
    edges = [
        Edge(a, e),
        Edge(a, h),
        Edge(b, f),
        Edge(c, g),
        Edge(d, f),
    ]
    best_order, crossings = _optimise_start(order, edges, 10)

    assert crossings == 0
    assert order == snapshot
    assert [v.id_from_json for v in best_order[1]] == ["A", "B", "D", "C"]
    assert [v.id_from_json for v in best_order[2]] == ["E", "H", "F", "G"]


def test_optimise_start_make_no_changes_to_already_stable_order() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    edges = [
        Edge(a, f),
        Edge(a, e),
        Edge(a, d),
        Edge(b, f),
        Edge(b, e),
        Edge(b, d),
        Edge(c, d),
        Edge(c, e),
        Edge(c, f),
    ]

    order = {1: [a, b, c], 2: [d, e, f]}
    edges_between = group_edges_by_layers(edges)
    initial_crossings = _count_crossings(edges_between, order)
    best_order, crossings = _optimise_start(order, edges, 10)
    assert crossings == initial_crossings
    assert best_order is not order
    assert best_order == order


def test_optimise_start_make_no_changes_to_already_optimal_order() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=1)
    d = make_vertex("D", layer=2)
    e = make_vertex("E", layer=2)
    f = make_vertex("F", layer=2)

    edges = [
        Edge(a, d),
        Edge(b, e),
        Edge(c, f),
    ]

    order = {1: [a, b, c], 2: [d, e, f]}

    with patch("app.sugiyama._sweep", wraps=_sweep) as spy:
        best_order, crossings = _optimise_start(order, edges, 10)

    assert spy.call_count == 2
    assert crossings == _count_crossings(group_edges_by_layers(edges), order)
    assert order == best_order
    assert best_order is not order


def test_gap_delta_remove_crossing() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=2)
    d = make_vertex("D", layer=2)

    edges = [Edge(a, d), Edge(b, c)]
    order = {1: [a, b], 2: [c, d]}
    neighs = children(edges)
    fixed_positions = {v: k for k, v in enumerate(order[c.layer])}

    count = _gap_delta(a, b, neighs, fixed_positions)

    assert count == -1


def test_gap_delta_with_shared_neighbour_remain_unchanged() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=2)
    d = make_vertex("D", layer=2)

    edges = [Edge(a, d), Edge(b, d)]
    order = {1: [a, b], 2: [c, d]}
    neighs = children(edges)
    fixed_positions = {v: k for k, v in enumerate(order[c.layer])}

    count = _gap_delta(a, b, neighs, fixed_positions)

    assert count == 0


def test_gap_delta_create_crossing() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=2)
    d = make_vertex("D", layer=2)

    edges = [Edge(a, c), Edge(b, d)]
    order = {1: [a, b], 2: [c, d]}
    neighs = children(edges)
    fixed_positions = {v: k for k, v in enumerate(order[c.layer])}

    count = _gap_delta(a, b, neighs, fixed_positions)

    assert count == 1


def test_gap_delta_with_no_neighbours_remain_unchanged() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=1)
    c = make_vertex("C", layer=2)
    d = make_vertex("D", layer=2)

    edges = [Edge(a, d)]
    order = {1: [a, b], 2: [c, d]}
    neighs = children(edges)
    fixed_positions = {v: k for k, v in enumerate(order[c.layer])}

    count = _gap_delta(a, b, neighs, fixed_positions)

    assert count == 0


def test_swap_delta_matches_count_crossings_on_random_graphs() -> None:
    rng = Random(1234)
    for _ in range(300):
        order, edges = random_layered_graph(rng)
        parents_map, children_map = parents(edges), children(edges)
        edges_between = group_edges_by_layers(edges)
        before = _count_crossings(edges_between, order)

        layer = rng.choice(sorted(order))
        i = rng.randrange(len(order[layer]) - 1)
        x, y = order[layer][i], order[layer][i + 1]

        above = {v: k for k, v in enumerate(order.get(layer - 1, []))}
        below = {v: k for k, v in enumerate(order.get(layer + 1, []))}
        delta = _swap_delta(x, y, parents_map, above, children_map, below)

        swapped = {k: list(v) for k, v in order.items()}
        swapped[layer][i], swapped[layer][i + 1] = y, x
        assert delta == _count_crossings(edges_between, swapped) - before


def test_adjacent_transposition_does_not_introduce_crossing() -> None:
    rng = Random(1234)
    improved = 0
    for _ in range(300):
        order, edges = random_layered_graph(rng)
        snapshot = {k: list(v) for k, v in order.items()}
        before = _count_crossings(group_edges_by_layers(edges), order)
        new_order = _adjacent_transposition(order, parents(edges), children(edges))
        after = _count_crossings(group_edges_by_layers(edges), new_order)

        if after < before:
            improved += 1
        assert [len(v) for v in new_order.values()] == [len(v) for v in order.values()]
        assert snapshot == order
        assert order is not new_order

    assert improved > 0


# ======================
# test initial orderings
# ======================


def test_init_orderings_with_diamond_graph() -> None:
    a = make_vertex("A", layer=1)
    b = make_vertex("B", layer=2)
    c = make_vertex("C", layer=2)
    d = make_vertex("D", layer=3)
    order = {1: [a], 2: [b, c], 3: [d]}
    edges = [Edge(a, b), Edge(a, c), Edge(c, d), Edge(b, d)]
    orderings = _init_orderings(order, edges, 24, 1)

    assert len(orderings) == 1


def test_init_orderings_are_reproducible(
    order_edge: tuple[dict[int, list[Vertex]], list[Edge]],
) -> None:

    order, edges = order_edge
    first_orderings = _init_orderings(order, edges, 24, 1)
    Vertex.reset_counter()
    order, edges = order_edge
    second_orderings = _init_orderings(order, edges, 24, 1)

    assert len(first_orderings) == len(second_orderings)
    assert all(
        first_orderings[i] == second_orderings[i] for i in range(len(first_orderings))
    )


def test_init_orderings_is_a_permutation_of_each_layer(
    order_edge: tuple[dict[int, list[Vertex]], list[Edge]],
) -> None:
    order, edges = order_edge
    orderings = _init_orderings(order, edges, 24, 1)
    for init_order in orderings:
        assert all(len(init_order[l]) == len(order[l]) for l in sorted(order))


def test_init_orderings_returns_exactly_n_starts_on_mid_size_graph() -> None:
    rng = Random(1234)
    order, edges = random_layered_graph(rng, h_min=5, h_max=7, w_min=5, w_max=7)

    widths = [len(vs) for vs in order.values()]
    total = prod(factorial(w) for w in widths)
    distinct = total if all(w <= 1 for w in widths) else total // 2
    n_starts = 24
    assert distinct >= n_starts

    orderings = _init_orderings(order, edges, n_starts, seed=1)
    assert len(orderings) == n_starts


def test_init_orderings_first_element_equals_input(
    order_edge: tuple[dict[int, list[Vertex]], list[Edge]],
) -> None:
    order, edges = order_edge
    snapshot = {l: list(vs) for l, vs in order.items()}
    orderings = _init_orderings(order, edges, 24, 1)
    assert orderings[0] == snapshot == order
    assert orderings[0] is not order


def test_init_orderings_terminate_gracefully() -> None:
    a = make_vertex("A")
    b = make_vertex("B")
    c = make_vertex("C")

    order = {1: [a, b, c]}
    edges: list[Edge] = []

    widths = [len(vs) for vs in order.values()]
    total = prod(factorial(w) for w in widths)
    distinct = total if all(w <= 1 for w in widths) else total // 2

    n_starts = 1000
    orderings = _init_orderings(order, edges, n_starts, 1)

    assert n_starts >= distinct
    assert len(orderings) == distinct


def test_init_orderings_have_unique_canonical_keys(
    order_edge: tuple[dict[int, list[Vertex]], list[Edge]],
) -> None:
    order, edges = order_edge
    orderings = _init_orderings(order, edges, 24, 1)
    keys = [_canonical_key(o) for o in orderings]
    assert len(keys) == len(set(keys))
