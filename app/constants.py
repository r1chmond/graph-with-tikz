TOP_LEVEL_KEYWORDS = frozenset(["orientation"])
GLOBAL_PROP_KEYWORDS = frozenset(["shapeFill", "shapeColor", "fontColor", "edgeColor"])
VERTEX_PROP_KEYWORDS = frozenset(["label", "type", "next"])
NEXT_ENTRY_KEYWORDS = frozenset(["id", "edge"])
CONFIG = {
    "orientation": frozenset(["td", "dt", "lr", "rl"]),
    "type": frozenset(["decision", "process", "terminator", "io"]),
}
RESERVED_KEYWORDS = frozenset(["dummy"])
