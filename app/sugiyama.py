import copy
from collections import defaultdict, deque
from itertools import combinations, pairwise, product
from math import factorial, prod
from random import Random
from typing import Literal

# from app import helper
from app.data import load_graph_data
from app.exceptions import InvalidValueError
from app.graph import Edge, Graph, Vertex


def draw_graph(current_filepath: str) -> Graph:
    validated_data = load_graph_data(current_filepath)
    # create graph from parsed data
    graph = Graph(validated_data)
    # invoke sugiyama framework methods
    dfs_cycle_removal(graph)
    layer_graph = longest_path_layer_assigment(graph)
    add_dummy_vertices(layer_graph)
    init_ordering(layer_graph)
    cross_reduction(layer_graph)
    x_assigned_graph = coordinate_assignment(layer_graph)
    set_orientation(x_assigned_graph)
    undo_reversed_edges(x_assigned_graph)
    return x_assigned_graph


def dfs_visit(
    graph: Graph, src: Vertex, visited: set[Vertex], stacked: set[Vertex]
) -> None:
    """
    Performs a depth-first search (DFS) visit on the given vertex in the graph.

    Args:
     graph  -- The graph to perform DFS on.
     src  -- The vertex to start the DFS visit from.
     visited -- A set of vertices already visited during the DFS.
     stacked -- A set of vertices currently in the DFS call stack.

    Note:
     This function modifies the visited and stacked sets in place.
     It modifies the graph by setting the `reversed` attribute of certain edges.
    """
    if src not in visited:
        visited.add(src)
        stacked.add(src)

        for edge in graph.all_outgoing_edges(src):
            if edge.tail in stacked:
                edge.reversed = True
                edge.head, edge.tail = edge.tail, edge.head
            else:
                dfs_visit(graph, edge.tail, visited, stacked)

        stacked.remove(src)


def dfs_cycle_removal(graph: Graph) -> None:
    """
    Uses dfs visits to remove cycles in the given graph.

    Args:
     graph -- The graph to perform cycle removal on.
    """
    visited: set[Vertex] = set()
    stacked: set[Vertex] = set()

    for v in graph.vertices:
        dfs_visit(graph, v, visited, stacked)


def topological_ordering(graph: Graph) -> list[Vertex]:
    """
    Performs topological ordering of vertices in a directed acyclic graph (DAG)
    using Kahn's algorithm.

    Args:
     graph -- The directed acyclic graph to perform topological ordering on.

    Returns:
     -- A list of vertices in topological order.

    """
    sorted_vertices: list[Vertex] = []
    source_vertices = (
        copy.copy(graph.get_source_vertices())
        if graph.get_source_vertices()
        else copy.copy(graph.vertices)
    )
    marked: set[Edge] = set()
    while source_vertices:
        src = source_vertices.pop()
        sorted_vertices.append(src)
        for edge in graph.all_outgoing_edges(src):
            if edge not in marked:
                marked.add(edge)
                tail = edge.tail
                # Check if all incoming edges of the tail vertex are marked
                if all(in_edge in marked for in_edge in graph.all_incoming_edges(tail)):
                    source_vertices.append(tail)

    return sorted_vertices


def longest_path_layer_assigment(graph: Graph) -> Graph:
    """
    Assigns layers to vertices in a graph based on the longest path algorithm.

    Args:
     graph -- The graph for which layers are to be assigned.

    Returns:
     Graph -- The graph with layers assigned to vertices.
    """
    vertices = topological_ordering(graph)
    for vertex in vertices:
        vertex.layer = 1

        for edge in graph.all_incoming_edges(vertex):
            head = edge.head
            vertex.layer = max(vertex.layer, head.layer + 1)

    return graph


def add_dummy_vertices(graph: Graph) -> dict[Edge, list[Vertex]]:
    """
      Add dummy vertices to achieve proper layering, ensuring that all edges have a span of 1.

    Args:
     graph (Graph) -- The graph to which dummy vertices are to be added.
    """
    chains: dict[Edge, list[Vertex]] = {}
    dummies: list[tuple[list[Vertex], bool]] = []

    for edge in graph.edges:
        layer_diff = edge.tail.layer - edge.head.layer

        original_edge = copy.copy(edge)
        if layer_diff > 1:
            end_vertex = edge.tail
            edge.tail = graph.add_dummy_vertex(edge.head.layer + 1)
            start_vertex = edge.tail
            dummies_on_edge = [start_vertex]

            for layer in range(edge.tail.layer + 1, end_vertex.layer):
                new_vertex = graph.add_dummy_vertex(layer)
                dummies_on_edge.append(new_vertex)

            dummies_on_edge.append(end_vertex)
            dummies.append((dummies_on_edge, edge.reversed))
            chains[original_edge] = dummies_on_edge[:-1]

    # Add edges between dummy vertices to maintain connectivity

    for original_edge, vertices in chains.items():
        for i in range(len(vertices) - 1):
            graph.add_edge(vertices[i], vertices[i + 1], 1, original_edge.reversed)
        graph.add_edge(vertices[-1], original_edge.tail, 1, original_edge.reversed)

    return chains


def init_ordering(graph: Graph) -> None:
    """
    Initialise vertex ordering within layers using depth-first search (DFS) traversal.

    Args:
     graph (Graph) -- The graph for which vertex ordering is to be initialised.
    """

    source_vertices = (
        deque(graph.get_source_vertices())
        if graph.get_source_vertices()
        else deque(graph.vertices)
    )

    ordered_vertices = defaultdict(list)
    visited = set()  # track visited vertices

    def dfs(current_vertex: Vertex) -> None:
        if current_vertex in visited:
            return
        visited.add(current_vertex)
        ordered_vertices[current_vertex.layer].append(current_vertex)
        # helper.remove_duplicates(ordered_vertices[current_vertex.layer])
        for edge in graph.all_outgoing_edges(current_vertex):
            dfs(edge.tail)

    while source_vertices:
        vertex = source_vertices.popleft()
        dfs(vertex)

    graph.update_ordering(ordered_vertices)


def cross_reduction(graph: Graph) -> None:
    layer_cross_minimisation(graph)
    sifting(graph)


def layer_cross_minimisation(graph: Graph) -> None:
    """
       Perform the first phase of TALA's(Terrastruct's AutoLayout Approach) method for minimising edge crossings.
    Args:
     graph (Graph) -- The graph for which edge crossings are to be minimised.
    Note:
     This function iteratively optimises the vertex ordering within layers to minimise edge crossings.
      It calculates the "adjacent delta" for each vertex, which represents the difference between its
      current position and the average position of its adjacent vertices in the ordering.
      Vertices are then sorted based on their adjacent delta values, and the ordering within each layer
      is updated accordingly.
    """
    max_iterations = 10
    i = 0
    ordering = graph.get_ordering()

    while i < max_iterations:
        for layer in range(1, graph.get_max_layer()):
            vertices = ordering[layer]
            adj_delta = 0.00
            vertices_adj_delta = []
            for vertex in vertices:
                for edge in graph.all_outgoing_edges(vertex):
                    tail = edge.tail
                    adj_delta += ordering[tail.layer].index(tail)
                num_of_tail_vertices = len(graph.all_outgoing_edges(vertex))
                if num_of_tail_vertices != 0:
                    adj_delta /= num_of_tail_vertices
                adj_delta = abs(adj_delta - ordering[vertex.layer].index(vertex))
                vertices_adj_delta.append((vertex, adj_delta))
                # sort by adjacent delta
            ordering[layer] = [
                v for v, _ in sorted(vertices_adj_delta, key=lambda x: x[1])
            ]
        i += 1


def group_edges_by_layers(edges: list[Edge]) -> dict[int, list[tuple[Vertex, Vertex]]]:
    edges_between: dict[int, list[tuple[Vertex, Vertex]]] = {}
    for e in edges:
        if e.tail.layer != e.head.layer + 1:
            raise InvalidValueError(
                f"The difference between tail layer and head layer must be 1. ({e.head}_L{e.head.layer},{e.tail}_L{e.tail.layer})"
            )
        edges_between.setdefault(e.head.layer, []).append((e.head, e.tail))
    return edges_between


def _count_crossings(
    edges_between: dict[int, list[tuple[Vertex, Vertex]]],
    order: dict[int, list[Vertex]],
) -> int:
    cross_count = 0
    for i, vertices in order.items():
        upper_positions = {v: k for k, v in enumerate(vertices)}
        lower_positions = {v: k for k, v in enumerate(order.get(i + 1, []))}
        edges = edges_between.get(i, [])
        for (u1, v1), (u2, v2) in combinations(edges, 2):
            if (upper_positions[u1] - upper_positions[u2]) * (
                lower_positions[v1] - lower_positions[v2]
            ) < 0:
                cross_count += 1

    return cross_count


def parents(edges: list[Edge]) -> dict[Vertex, list[Vertex]]:
    neigbours: dict[Vertex, list[Vertex]] = {}
    for edge in edges:
        neigbours.setdefault(edge.tail, []).append(edge.head)

    return neigbours


def children(edges: list[Edge]) -> dict[Vertex, list[Vertex]]:
    neigbours: dict[Vertex, list[Vertex]] = {}
    for edge in edges:
        neigbours.setdefault(edge.head, []).append(edge.tail)

    return neigbours


def _barycenter_layer(
    fixed_layer_order: list[Vertex],
    layer_to_reorder: list[Vertex],
    neighbours: dict[Vertex, list[Vertex]],
) -> list[Vertex]:
    """Reorder a layer of vertices based on the positions of their neighbours.

    Vertices with neighbours are sorted by their average neighbour index
    (barycenter) in the fixed layer. Vertices without neighbours retain their
    original positions, while movable vertices fill the remaining positions.
    Sorting is stable, so ties preserve the original relative order.

    Returns:
        A reordered copy of the layer, preserving all original vertices.
    """
    positions = {v: i for i, v in enumerate(fixed_layer_order)}

    anchored_vertices: list[tuple[Vertex, int]] = []  # (v, index)
    movable_vertices: list[tuple[Vertex, float]] = []  # (v, barycenter)
    for i, vertex in enumerate(layer_to_reorder):
        nbrs = neighbours.get(vertex, [])
        if not nbrs:
            anchored_vertices.append((vertex, i))
        else:
            barycenter = sum(positions[n] for n in nbrs) / len(nbrs)
            movable_vertices.append((vertex, barycenter))

    movable_vertices = sorted(movable_vertices, key=lambda x: x[1])
    result: list[Vertex] = []
    i = 0
    j = 0
    k = 0
    while i < len(anchored_vertices) and j < len(movable_vertices):
        anchored_vertex, index = anchored_vertices[i]
        if k == index:
            result.append(anchored_vertex)
            i += 1
        else:
            movable_vertex, _ = movable_vertices[j]
            result.append(movable_vertex)
            j += 1
        k += 1

    while i < len(anchored_vertices):
        anchored_vertex, _ = anchored_vertices[i]
        result.append(anchored_vertex)
        i += 1

    while j < len(movable_vertices):
        movable_vertex, _ = movable_vertices[j]
        result.append(movable_vertex)
        j += 1

    return result


def _sweep(
    order: dict[int, list[Vertex]],
    neighbours_map: dict[Vertex, list[Vertex]],
    direction: Literal["down", "up"],
) -> dict[int, list[Vertex]]:

    if not order:
        raise InvalidValueError("Order cannot be empty")
    if direction not in ("down", "up"):
        raise InvalidValueError(f"Unknown direction: {direction!r}")

    reverse = direction == "up"

    sorted_items = sorted(order.items(), key=lambda kv: kv[0], reverse=reverse)
    new_order: dict[int, list[Vertex]] = {}
    first_layer, first_vertices = sorted_items[0]
    new_order[first_layer] = list(first_vertices)

    for (prev_layer, _), (layer, vertices_to_reorder) in pairwise(sorted_items):
        new_order[layer] = _barycenter_layer(
            new_order[prev_layer], vertices_to_reorder, neighbours_map
        )

    return new_order


def _optimise_start(
    order: dict[int, list[Vertex]], edges: list[Edge], max_iterations: int
) -> tuple[dict[int, list[Vertex]], int]:
    if max_iterations < 1:
        raise InvalidValueError(
            f"Maximum must be greater than or equal to 1. max_iterations = {max_iterations}"
        )
    edges_between = group_edges_by_layers(edges)
    parents_map = parents(edges)
    children_map = children(edges)

    cur_order = order
    best = (
        {k: list(v) for k, v in order.items()},
        _count_crossings(edges_between, order),
    )

    sweeps: list[tuple[Literal["down", "up"], dict[Vertex, list[Vertex]]]] = [
        ("down", parents_map),
        ("up", children_map),
    ]
    for _ in range(max_iterations):
        improved = False
        for direction, relation_map in sweeps:
            cur_order = _sweep(cur_order, relation_map, direction)
            crossings = _count_crossings(edges_between, cur_order)

            if crossings < best[1]:
                best = (cur_order, crossings)
                improved = True

        if not improved:
            break

    return best


def _gap_delta(
    x: Vertex,
    y: Vertex,
    neighbours: dict[Vertex, list[Vertex]],
    fixed_positions: dict[Vertex, int],
) -> int:
    """
    gap - is the space between the vertices where the edges go
    Calc the diff between number of crossings before swapping the
    x, y position and after.

    y is immediately right of x, so

    before case - pos x is always less that pos y therefore focus only on the
    neighbours. x(u1) and y(u2) edges cross when v1 > v2.

    after case - similarly, we can ignore y(u2) and x(u1). They cross when
    v1 < v2

    Hence the position of x and y are not needed.
    complexity: deg(x) * deg(y)
    """
    before_count = 0
    after_count = 0

    for v1, v2 in product(neighbours.get(x, []), neighbours.get(y, [])):
        if fixed_positions[v1] > fixed_positions[v2]:
            before_count += 1
        elif fixed_positions[v1] < fixed_positions[v2]:
            after_count += 1

    return after_count - before_count


def _get_positions(order: dict[int, list[Vertex]], layer: int) -> dict[Vertex, int]:
    return {v: k for k, v in enumerate(order.get(layer, []))}


def _swap_delta(
    x: Vertex,
    y: Vertex,
    parents_map: dict[Vertex, list[Vertex]],
    above_positions: dict[Vertex, int],
    children_map: dict[Vertex, list[Vertex]],
    below_positions: dict[Vertex, int],
) -> int:
    """
    the sum of the gap delta above and below
    """

    return _gap_delta(x, y, parents_map, above_positions) + _gap_delta(
        x, y, children_map, below_positions
    )


def _adjacent_transposition(
    order: dict[int, list[Vertex]],
    parents_map: dict[Vertex, list[Vertex]],
    children_map: dict[Vertex, list[Vertex]],
) -> dict[int, list[Vertex]]:
    """
    scan each layer until there is no swap.
    continue iteration until there is no changes in the entire graph.
    """
    new_order = {l: list(v) for l, v in order.items()}

    changed = True
    while changed:
        changed = False
        for layer in sorted(order):
            swapped = True
            while swapped:
                swapped = False
                vertices = new_order.get(layer, [])
                above_positions = _get_positions(new_order, layer - 1)
                below_positions = _get_positions(new_order, layer + 1)
                for i in range(len(vertices) - 1):
                    x, y = i, i + 1
                    if (
                        _swap_delta(
                            vertices[x],
                            vertices[y],
                            parents_map,
                            above_positions,
                            children_map,
                            below_positions,
                        )
                        < 0
                    ):
                        new_order[layer][x], new_order[layer][y] = (
                            new_order[layer][y],
                            new_order[layer][x],
                        )
                        swapped = True
                        changed = True

    return new_order


def _canonical_key(order: dict[int, list[Vertex]]) -> tuple[tuple[int, ...], ...]:
    """
    canonicalisation - converting an object with multiple forms to
    its standard or canonical form.
    All layers reversed key
    """
    key = tuple(tuple(v.id for v in order[l]) for l in sorted(order))
    mirror = tuple(vs[::-1] for vs in key)
    return min(key, mirror)


def _explore(
    sources: list[Vertex],
    children_map: dict[Vertex, list[Vertex]],
    *,
    depth_first: bool,
    reverse_children: bool,
) -> list[Vertex]:
    visited: set[Vertex] = set()
    path: list[Vertex] = []
    sta_que: deque[Vertex] = deque()

    for src in sources:
        if src in visited:
            continue
        visited.add(src)
        sta_que.append(src)
        while sta_que:
            v = sta_que.pop() if depth_first else sta_que.popleft()
            path.append(v)
            kids = children_map.get(v, [])
            kids = kids[::-1] if reverse_children else list(kids)

            for kid in reversed(kids) if depth_first else kids:
                if kid not in visited:
                    visited.add(kid)
                    sta_que.append(kid)

    return path


def _build_layers_from_path(
    initial_order: dict[int, list[Vertex]], path: list[Vertex]
) -> dict[int, list[Vertex]]:
    positions = {v: i for i, v in enumerate(path)}
    layers = {
        l: sorted(vs, key=lambda v: positions[v]) for l, vs in initial_order.items()
    }

    return layers


def _init_orderings(
    initial_order: dict[int, list[Vertex]], edges: list[Edge], n_starts: int, seed: int
) -> list[dict[int, list[Vertex]]]:
    if n_starts < 1:
        raise InvalidValueError(f"n starts must be >= 1, got {n_starts}")

    rng = Random(seed)

    parents_map, children_map = parents(edges), children(edges)
    all_vertices = [v for l in sorted(initial_order) for v in initial_order[l]]
    sources = [v for v in all_vertices if v not in parents_map]

    widths = [len(v) for v in initial_order.values()]
    total = prod(factorial(w) for w in widths)
    distinct = total if all(w <= 1 for w in widths) else total // 2
    target = min(n_starts, distinct)

    seen: set[tuple] = set()
    result: list[dict[int, list[Vertex]]] = []

    def try_add(candidate: dict[int, list[Vertex]]) -> None:
        key = _canonical_key(candidate)
        if key not in seen:
            seen.add(key)
            result.append(candidate)

    try_add({l: list(vs) for l, vs in initial_order.items()})

    for depth_first in (True, False):
        for reverse_children in (False, True):
            for reverse_sources in (False, True):
                if len(result) >= target:
                    return result
                path = _explore(
                    sources[::-1] if reverse_sources else sources,
                    children_map,
                    depth_first=depth_first,
                    reverse_children=reverse_children,
                )
                try_add(_build_layers_from_path(initial_order, path))

    attempts, budget = 0, n_starts * 10

    while len(result) < target and attempts < budget:
        attempts += 1
        try_add({l: rng.sample(vs, k=len(vs)) for l, vs in initial_order.items()})

    return result


def sifting(graph: Graph) -> None:
    """
    Performs the second phase of TALA's(Terrastruct's AutoLayout Approach) method for minimising edge crossings.

    Args:
     graph (Graph) -- The graph for which edge crossings are to be minimised.

    Note:
     The function iteratively optimises the vertex ordering within layers to minimise edge crossings.
      It calculates the degree of each vertex (number of incoming and outgoing edges),
      sorts vertices based on their degrees, and performs vertex swaps to reduce edge crossings.
      The best vertex ordering after swaps is selected based on the minimum number of edge crossings.
    """
    # sifting
    ordering = graph.get_ordering()
    max_iterations = 10
    vertices_degree = []
    # get the degree of each vertex
    for vertex in graph.vertices:
        incoming = len(graph.all_incoming_edges(vertex))
        outgoing = len(graph.all_outgoing_edges(vertex))
        degree = incoming + outgoing
        vertices_degree.append((vertex, degree))

    # sort by highest degree
    vertices_q = [v for v, _ in sorted(vertices_degree, key=lambda x: x[1])]
    vertices_q.reverse()
    for _ in range(max_iterations):
        for vertex in vertices_q:
            vertices_on_layer = ordering.get(vertex.layer, [])

            best = []
            for sibling in vertices_on_layer:
                crossing = 0
                # swap vertices
                v_index = vertices_on_layer.index(vertex)
                s_index = vertices_on_layer.index(sibling)
                vertices_on_layer[v_index], vertices_on_layer[s_index] = sibling, vertex

                crossing += count_crossing_above_vertex(vertex, graph)
                crossing += count_crossing_below_vertex(vertex, graph)
                best.append((copy.copy(vertices_on_layer), crossing))

                # swap vertices back
                # at this point, s_index is the index of vertex
                # and v_index is the index of sibling
                vertices_on_layer[v_index], vertices_on_layer[s_index] = vertex, sibling

            new_ordering = min(best, key=lambda x: x[1])[0]
            ordering[vertex.layer] = new_ordering


def count_crossing_above_vertex(vertex: Vertex, graph: Graph) -> int:
    """
    Counts the number of edges crossing above a given vertex in a graph.

    Args:
     vertex -- The vertex above which crossings are counted.
     graph -- The graph in which crossings are counted.

    Returns:
     (int) -- The number of crossings above the vertex.
    """
    crossing = 0
    incoming_edges = graph.all_incoming_edges(vertex)
    for edge in incoming_edges:
        head = edge.head
        tail = edge.tail

        head_index = graph.get_ordering().get(head.layer, []).index(head)
        tail_index = graph.get_ordering().get(tail.layer, []).index(tail)

        vertices_on_layer = graph.get_ordering().get(head.layer, [])
        for v_index, v in enumerate(vertices_on_layer):
            outgoing = graph.all_outgoing_edges(v)
            for out_edge in outgoing:
                out_edge_tail_index = (
                    graph.get_ordering()
                    .get(out_edge.tail.layer, [])
                    .index(out_edge.tail)
                )
                if (v_index > head_index and out_edge_tail_index < tail_index) or (
                    v_index < head_index and out_edge_tail_index > tail_index
                ):
                    crossing += 1

    return crossing


def count_crossing_below_vertex(vertex: Vertex, graph: Graph) -> int:
    """
    Counts the number of edges crossing below a given vertex in a graph.

    Args:
     vertex -- The vertex above which crossings are counted.
     graph -- The graph in which crossings are counted.

    Returns:
     (int) -- The number of crossings below the vertex.
    """
    crossing = 0
    outgoing_edges = graph.all_outgoing_edges(vertex)
    for edge in outgoing_edges:
        head = edge.head
        tail = edge.tail

        head_index = graph.get_ordering().get(head.layer, []).index(head)
        tail_index = graph.get_ordering().get(tail.layer, []).index(tail)

        vertices_on_layer = graph.get_ordering().get(tail.layer, [])
        for v_index, v in enumerate(vertices_on_layer):
            incoming = graph.all_incoming_edges(v)
            for in_edge in incoming:
                in_edge_head_index = (
                    graph.get_ordering().get(in_edge.head.layer, []).index(in_edge.head)
                )
                if (v_index > tail_index and in_edge_head_index < head_index) or (
                    v_index < tail_index and in_edge_head_index > head_index
                ):
                    crossing += 1

    return crossing


def coordinate_assignment(graph: Graph) -> Graph:
    """
    Assigns coordinates to vertices in the graph using the up and down sweep.

    Parameters:
    - graph (Graph) -- The graph to assign coordinates to.
    """
    positioned_vertices = {}
    for layer_vertices in graph.get_ordering().values():
        for i, vertex in enumerate(layer_vertices):
            positioned_vertices[vertex] = i

    for _ in range(2):
        down_sweep_assignment(graph, positioned_vertices)
        up_sweep_assignment(graph, positioned_vertices)

    for vertex, x in positioned_vertices.items():
        vertex.position = x, vertex.layer * 4

    return graph


def down_sweep_assignment(graph: Graph, vertices_position: dict[Vertex, int]) -> None:
    """
    Assign positions to vertices in the graph using an up-sweep approach.

    Parameters:
     graph (Graph) -- The graph to assign positions to.
     vertices_position (Dict[Vertex, int]) -- Dictionary mapping vertices to their positions.
    """
    for layer in range(2, graph.get_max_layer() + 1):
        layer_vertices = graph.get_ordering().get(layer, [])

        for vertex in layer_vertices:
            incoming_positions = [
                vertices_position.get(e.head, 0)
                for e in graph.all_incoming_edges(vertex)
            ]

            position = median_position(incoming_positions)
            vertices_position[vertex] = adjust_vertex_position(
                vertex, position, vertices_position, graph.get_ordering()
            )


def up_sweep_assignment(graph: Graph, vertices_position: dict[Vertex, int]) -> None:
    """
    Assign positions to vertices in the graph using an up-sweep approach.

    Parameters:
     graph (Graph) -- The graph to assign positions to.
     vertices_position (Dict[Vertex, int]) -- Dictionary mapping vertices to their positions.
    """

    # Iterate over layers of the graph in reverse order
    for layer in range(graph.get_max_layer() - 1, 0, -1):
        layer_vertices = graph.get_ordering().get(layer, [])
        for vertex in layer_vertices:
            outgoing_positions = [
                vertices_position.get(e.tail, 0)
                for e in graph.all_outgoing_edges(vertex)
            ]
            position = median_position(outgoing_positions)
            vertices_position[vertex] = adjust_vertex_position(
                vertex, position, vertices_position, graph.get_ordering()
            )


def adjust_vertex_position(
    vertex: Vertex,
    position: int,
    positioned_vertices: dict[Vertex, int],
    ordering: dict[int, list[Vertex]],
) -> int:
    """
    Adjusts the position of a vertex based on its neighbours within a layer.

    Args:
     vertex -- The vertex whose position is to be adjusted.
     position -- The initial position of the vertex.
     vertices_position -- A dictionary mapping vertices to their positions.
     ordering -- A dictionary mapping layer numbers to lists of vertices in that layer.

    Returns:
     (int) -- The adjusted position of the vertex.
    """
    vertices_on_layer = ordering.get(vertex.layer, [])
    leftmost = None
    rightmost = None

    # closest vertices already positioned to the left
    leftmost_list = [
        v
        for v in vertices_on_layer
        if v in positioned_vertices
        and v != vertex
        and positioned_vertices.get(v, 0) < positioned_vertices.get(vertex, 0)
    ]
    if leftmost_list:
        leftmost = max(leftmost_list, key=lambda x: positioned_vertices.get(x, 0))

    # closest vertices already positioned to the right
    rightmost_list = [
        v
        for v in vertices_on_layer
        if v in positioned_vertices
        and v != vertex
        and positioned_vertices.get(v, 0) > positioned_vertices.get(vertex, 0)
    ]
    if rightmost_list:
        rightmost = min(rightmost_list, key=lambda x: positioned_vertices.get(x, 0))

    vertex_width = 4
    vertex_offset = 4
    min_x, max_x = 0, 0
    if leftmost and rightmost:
        min_x = positioned_vertices.get(leftmost, 0) + vertex_width + vertex_offset
        max_x = (
            positioned_vertices.get(rightmost, len(positioned_vertices)) - vertex_width
        )

    return min(max(position, min_x), max_x)


def median_position(vertices_position: list[int]) -> int:
    """
    Get the median position of a list of vertex positions.

    Parameters:
     vertices_position (List[Vertex]) -- A list of vertex positions.

    Returns:
     int -- The median position of the vertex positions.
    """
    if not vertices_position:
        return 0

    n = len(vertices_position)

    if n % 2 != 0:
        idx = n // 2
        return vertices_position[idx]
    else:
        mid_r = vertices_position[n // 2]
        mid_l = vertices_position[(n // 2) - 1]
        return (mid_r + mid_l) // 2


def right_to_left(graph: Graph) -> None:
    """90 degrees counterclockwise rotation of the graph(graph has the bottom to top orientation)"""
    for vertex in graph.vertices:
        x, y = vertex.position
        vertex.position = -y, x


def left_to_right(graph: Graph) -> None:
    """90 degrees clockwise rotation of the graph(graph has the bottom to top orientation)"""
    for vertex in graph.vertices:
        x, y = vertex.position
        vertex.position = y, -x


def top_to_bottom(graph: Graph) -> None:
    """Reflection in the x_axis of the graph(graph has the bottom to top orientation)"""
    for vertex in graph.vertices:
        _, y = vertex.position
        vertex.position = _, -y


def set_orientation(graph: Graph) -> None:
    """Set the orientation of the given graph."""
    match graph.orientation:
        case "dt":
            return
        case "lr":
            left_to_right(graph)
        case "rl":
            right_to_left(graph)
        case _:
            top_to_bottom(graph)


def undo_reversed_edges(graph: Graph) -> None:
    """Undo the reversed edges of the given graph."""
    for edge in graph.edges:
        if edge.reversed:
            edge.head, edge.tail = edge.tail, edge.head
            edge.reversed = False
