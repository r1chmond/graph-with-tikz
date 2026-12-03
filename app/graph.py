from typing import Any

from app.constants import GLOBAL_PROP_KEYWORDS, TOP_LEVEL_KEYWORDS


class Vertex:
    def __init__(
        self,
        vertex_id: str,
        vertex_type: str,
        shape_fill: str,
        shape_color: str,
        font_color: str,
        label: str = "",
        layer: int = 0,
        is_dummy: bool = False,
        position: tuple[int, int] = (0, 0),
    ) -> None:
        """
        Initialise a Vertex object
        Args:
            vertex_id (str) -- The unique identifier of the vertex.
            vertex_type (str) -- The type of the vertex(eg: process, terminal, etc.).
            shape_fill (str) -- The fill color of the vertex shape.
            shape_color (str) -- The outline color of the vertex shape.
            font_color (str) -- The color of the font used to label the vertex.
            label (str, optional) -- The label of the vertex (default "").
            layer (int, optional) -- The layer of the vertex (default 0).
            position (Tuple[int,int], optional) -- The position of the vertex (default (0,0)).
        """
        self._vertex_id = vertex_id  # id doesnt change
        self.label = label
        self.layer = layer
        self.vertex_type = vertex_type
        self.shape_fill = shape_fill
        self.shape_color = shape_color
        self.font_color = font_color
        self.is_source = False
        self.is_sink = False
        self.is_dummy = is_dummy
        self.position = position

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vertex):
            return NotImplemented
        return self.vertex_id == other.vertex_id

    def __hash__(self) -> int:
        return hash(self.vertex_id)

    @property
    def vertex_id(self) -> str:
        return self._vertex_id

    def __repr__(self) -> str:
        symbol = ""
        if self.is_source:
            symbol = "+"
        elif self.is_sink:
            symbol = "-"
        return f"{symbol}V<{self.vertex_id}>_{self.layer}"


class Edge:
    def __init__(
        self,
        head: Vertex,
        tail: Vertex,
        weight: int = 1,
        reversed: bool = False,
        edge_color: str = "black",
    ) -> None:
        """
        Initialize an Edge object.

        Args:
            head (Vertex) -- The head vertex of the edge.
            tail (Vertex) -- The tail vertex of the edge.
            weight (int, optional) -- The weight of the edge (default 1).
            edge_color (str, optional) -- The color of the edge (default "black").
        """
        self.head = head
        self.tail = tail
        self.weight = weight
        self.edge_color = edge_color
        self.reversed = reversed

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Edge):
            return NotImplemented
        return (
            self.head == other.head
            and self.tail == other.tail
            and self.weight == other.weight
        )

    def __hash__(self) -> int:
        return hash((self.head, self.tail, self.weight))

    def __repr__(self) -> str:
        return f"{self.head} --{self.weight}-> {self.tail}"


class Graph:
    def __init__(self, data: dict[str, Any]) -> None:
        """
        Initialize a Graph object.

        Args:
            data -- The validated data to create the graph from.
        """
        self._validated_data = data
        self.vertices: list[Vertex] = []
        self.orientation: str = ""
        self.font_color: str = ""
        self.shape_color: str = ""
        self.shape_fill: str = ""
        self.edge_color: str = ""
        self.dummy_count: int = 0
        self.dummies: list[Vertex] = []
        self.set_graph_styles()
        self.edges = self.create_edges(self.get_vertices_from_data())
        self.ordering: dict[int, list[Vertex]] = {}

    def get_vertices_from_data(self) -> dict[str, Any]:
        """
        Extract vertices data from the parsed data.
        Args:
            data  -- The parsed data containing information about vertices.
        Returns:
            dict[str,dict[str,str]] -- A dictionary containing only the vertices data, with their id as key.
        """
        vertices_from_data = {
            key: val
            for key, val in self._validated_data.items()
            if key not in GLOBAL_PROP_KEYWORDS and key not in TOP_LEVEL_KEYWORDS
        }
        next_vertices: list[str] = []
        for props in vertices_from_data.values():
            next_value: list[dict[str, str]] | None = props.get("next")

            if next_value:
                for connection in next_value:
                    v_id = connection.get("id")
                    if v_id:
                        next_vertices.append(v_id)

        for vertex_id in next_vertices:
            if vertex_id not in vertices_from_data:
                vertices_from_data[vertex_id] = {}

        return vertices_from_data

    def update_vertices(self) -> None:
        """Update the vertices list based on the edges."""
        for edge in self.edges:
            self.vertices.append(edge.head)
            self.vertices.append(edge.tail)

    def get_num_of_vertices(self) -> int:
        return len(self.vertices)

    def add_edge(
        self, head: Vertex, tail: Vertex, weight: int = 1, reversed: bool = False
    ) -> None:
        """
        Add a new edge to the graph.

        Args:
            head (Vertex) -- The head vertex of the edge.
            tail (Vertex) -- The tail vertex of the edge.
            weight (int, optional) -- The weight of the edge (default 1).
            is_reversed (bool, optional) -- Whether the edge is reversed (default False).
        """
        new_edge = Edge(head, tail, weight, reversed)
        self.edges.append(new_edge)
        if head not in self.vertices:
            self.vertices.append(head)
        if tail not in self.vertices:
            self.vertices.append(tail)

    def add_dummy_vertex(self, layer: int, font_color: str = "white") -> Vertex:
        self.dummy_count += 1
        vertex = Vertex(
            f"dummy{self.dummy_count}",
            "dummy",
            "white",
            "black",
            font_color,
            "dummy",
            layer,
            is_dummy=True,
        )
        self.dummies.append(vertex)
        return vertex

    def create_edges(self, data_vertices: dict[str, Any]) -> list[Edge]:
        """
        Create edges between vertices based on the provided data.
        Args:
            data_vertices -- dictionary containing vertex IDs as keys and details as values.
        Returns:
            list[Edge] -- list of edges created between vertices.
        """
        vertex_mapping = self.create_vertices(data_vertices)
        edges: list[Edge] = []
        for vertex_id, detail in data_vertices.items():
            next_vertices = detail.get("next", [])
            connected_nodes = [
                (node.get("id", ""), node.get("edge", "")) for node in next_vertices
            ]
            head = vertex_mapping.get(vertex_id)
            if head:
                edges.extend(
                    [
                        Edge(head, vertex_mapping[next_id])
                        for next_id, _ in connected_nodes
                    ]
                )
        # helper.remove_duplicates(edges)
        return edges

    def create_vertices(
        self, data_vertices: dict[str, dict[str, str]]
    ) -> dict[str, Vertex]:
        """
        Create vertices based on the provided data.
        Args:
            data_vertices  -- dictionary containing vertex IDs as keys and details as values.
        Returns:
            dict[str,Vertex] -- Dictionary containing vertex IDs as keys and is corresponding Vertex as values.
        """

        vertex_mapping = {}

        for vertex_id, detail in data_vertices.items():
            label = detail.get("label", "default")
            vertex_type = detail.get("type", "terminator")
            text_color = detail.get("fontColor", self.font_color)
            fill_color = detail.get("shapeFill", self.shape_fill)
            shape_color = detail.get("shapeColor", self.shape_color)
            vertex = Vertex(
                vertex_id, vertex_type, fill_color, shape_color, text_color, label
            )
            vertex_mapping[vertex_id] = vertex
            self.vertices.append(vertex)
        return vertex_mapping

    def add_vertex(self, vertex_id: str) -> Vertex:
        new_vertex = Vertex(
            vertex_id, "terminator", "white", "black", "black", "default"
        )
        self.vertices.append(new_vertex)
        return new_vertex

    def set_graph_styles(
        self,
    ) -> None:
        self.orientation = self._validated_data.get("orientation", "td")
        self.font_color = self._validated_data.get("fontColor", "black")
        self.shape_color = self._validated_data.get("shapeColor", "black")
        self.shape_fill = self._validated_data.get("shapeFill", "white")
        self.edge_color = self._validated_data.get("edgeColor", "black")

    def all_outgoing_edges(self, vertex: Vertex) -> list[Edge]:
        """
        Get all outgoing edges of a given vertex.
        Args:
            vertex (Vertex) -- The vertex whose outgoing edges are to be retrieved.
        Returns:
            list[Edge] -- List of outgoing edges from the given vertex
        """
        return [edge for edge in self.edges if edge.head == vertex]

    def all_incoming_edges(self, vertex: Vertex) -> list[Edge]:
        """
        Get all incoming edges of a given vertex.
        Args:
            vertex (Vertex) -- The vertex whose incoming edges are to be retrieved.
        Returns:
            List[Edge] -- List of incoming edges from the given vertex
        """
        return [edge for edge in self.edges if edge.tail == vertex]

    def get_vertex(self, vertex_id: str) -> Vertex | None:
        """
        Get a vertex by its ID.
        Args:
            vertex_id (str) -- The ID of the vertex to retrieve.
        Returns:
            Vertex or None -- The vertex with the given ID if found, otherwise None.
        """
        for v in self.vertices:
            if vertex_id == v.vertex_id:
                return v
        return None

    def get_vertices(self) -> list[Vertex]:
        return self.vertices

    def get_source_vertices(self) -> list[Vertex]:
        """
        Get vertices with no incoming edges.
        Returns:
            list[Vertex] -- list of source vertices.
        """
        source_vertices = []
        for vertex in self.vertices:
            if len(self.all_incoming_edges(vertex)) == 0:
                vertex.is_source = True
                source_vertices.append(vertex)
        return source_vertices

    def get_max_layer(
        self,
    ) -> int:
        """
        Get the maximum layer among all vertices.
        Returns:
            int -- The maximum layer value found among all vertices
        """
        max_layer = 0
        for vertex in self.vertices:
            max_layer = max(max_layer, vertex.layer)
        return max_layer

    def get_ordering(self) -> dict[int, list[Vertex]]:
        return self.ordering

    def update_ordering(self, new_ordering: dict[int, list[Vertex]]) -> None:
        self.ordering = new_ordering
