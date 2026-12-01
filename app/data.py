from typing import Any

from app.file_handler import read
from app.graph_validator import validate_graph_data
from app.json_parser import parse_json_data


def load_graph_data(path: str) -> dict[str, Any]:
    content = read(path)
    parsed_data = parse_json_data(content)
    return validate_graph_data(parsed_data)
