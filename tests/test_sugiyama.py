from app.graph import Graph, Vertex
from app.sugiyama import add_dummy_vertices, longest_path_layer_assigment


def test_dummies_on_different_long_edges_have_distinct_ids(
    graph: Graph,
) -> None:
    add_dummy_vertices(graph)
    created = graph.dummies
    surviving = [v for v in graph.vertices if v.is_dummy]
    assert len(created) == graph.dummy_count
    assert len(surviving) == graph.dummy_count
    assert {v.vertex_id for v in created} == {v.vertex_id for v in surviving}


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
    first_graph_dummies = [v for v in first_graph.vertices if v.is_dummy]
    second_graph_dummies = [v for v in second_graph.vertices if v.is_dummy]
    assert len(first_graph_dummies) == len(second_graph_dummies) == 3
    assert first_graph_dummies == second_graph_dummies
