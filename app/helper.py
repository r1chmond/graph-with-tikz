from collections import OrderedDict
from typing import Any

from app.graph import Graph, Vertex


def remove_duplicates(elements: list[Any]) -> None:
    """
    Remove duplicate elements from a list(hashable elements).
    Args:
        elements (List[Any]) -- List of elements to remove duplicates from.
    """
    # Check if the is not empty and elements are tuples
    if elements and isinstance(elements[0], tuple):
        seen = OrderedDict()
        for element in elements:
            if element[0] not in seen:
                seen[element[0]] = element
        elements.clear()
        elements.extend(list(seen.values()))

    else:
        seen = OrderedDict()
        for element in elements:
            if element not in seen:
                seen[element] = None
        elements.clear()
        elements.extend(list(seen.keys()))


def is_acyclic(graph: Graph) -> bool:
    def dfs(
        graph: Graph, src: Vertex, visited: set[Vertex], stacked: set[Vertex]
    ) -> bool:
        visited.add(src)
        stacked.add(src)
        try:
            for edge in graph.all_outgoing_edges(src):
                neighbour = edge.tail
                if neighbour in stacked:
                    return False
                if neighbour not in visited:  # noqa: SIM102
                    if not dfs(graph, edge.tail, visited, stacked):
                        return False

        finally:
            stacked.remove(src)
        return True

    stacked: set[Vertex] = set()
    visited: set[Vertex] = set()

    return all(
        dfs(graph, v, visited, stacked) for v in graph.vertices if v not in visited
    )
