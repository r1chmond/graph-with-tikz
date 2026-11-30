from typing import Any

from app.constants import (
    GLOBAL_PROP_KEYWORDS,
    TOP_LEVEL_KEYWORDS,
)
from app.exceptions import InvalidValueError, ValidationError

# def validate_graph_data(data: object) -> dict[str, Any]: ...


def _is_vertex_entry(key: str) -> bool:
    return key not in GLOBAL_PROP_KEYWORDS and key not in TOP_LEVEL_KEYWORDS


def _normalise_id(value: object, *, content: str) -> str:
    if isinstance(value, (int, float, str)):
        return str(value)
    else:
        raise InvalidValueError(content)


def _normalise_key(key: object) -> str:
    if isinstance(key, (int, float)):
        return str(key)
    else:
        raise ValidationError()


def _normalise_next(vertex_id: str, value: object) -> list[dict[str, str]]:
    if isinstance(value, dict):
        next_value = value.get("next")
    result: list[dict[str, str]] = []
    if next_value:
        for connection in next_value:
            temp_dict: dict[str, str] = {}
            for key, val in connection.items():
                normalised_key = _normalise_key(key)
                normalised_val = _normalise_key(val)
                temp_dict[normalised_key] = normalised_val

            if temp_dict not in result:
                result.append(temp_dict)
    return result


# def _validate_vertex(vertex_id: str, props: object) -> dict[str, Any]: ...


# def _validate_config_value(key: str, value: object) -> None: ...
