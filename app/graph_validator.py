import math

from app.constants import (
    GLOBAL_PROP_KEYWORDS,
    TOP_LEVEL_KEYWORDS,
)
from app.exceptions import InvalidValueError, ValidationError

# def validate_graph_data(data: object) -> dict[str, Any]: ...


def _is_vertex_entry(key: str) -> bool:
    return key not in GLOBAL_PROP_KEYWORDS and key not in TOP_LEVEL_KEYWORDS


def _normalise_value(value: object, *, context: str) -> str:
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise InvalidValueError(f"{context}: NaN or Inf is not allowed")
        return str(value)

    if isinstance(value, bool):
        raise InvalidValueError(f"{context}: bool is not allowed")

    if isinstance(value, str):
        trimmed_value = "".join(value.split())
        if trimmed_value == "":
            raise InvalidValueError(
                f"{context}: empty or whitespace string is not allowed"
            )
        return trimmed_value

    if isinstance(value, int):
        return str(value)

    raise InvalidValueError(f"{context}: not allowed")


def _normalise_key(key: object, context: str) -> str:
    return _normalise_value(key, context=context)


def _normalise_next(vertex_id: str, value: object) -> list[dict[str, str]]:
    if not isinstance(value, dict):
        return []

    next_value = value.get("next")
    if not next_value:
        return []

    result: list[dict[str, str]] = []
    seen: set[tuple[tuple[str, str], ...]] = set()
    for connection in next_value:
        temp_dict: dict[str, str] = {}
        for key, val in connection.items():
            normalised_key = _normalise_key(
                key, f"Invalid 'next' key at vertex: {vertex_id}"
            )
            normalised_val = _normalise_value(
                val, context=f"Invalid 'next' value at vertex: {vertex_id}"
            )
            temp_dict[normalised_key] = normalised_val

        dict_tuple = tuple(sorted(temp_dict.items()))
        if dict_tuple not in seen:
            seen.add(dict_tuple)
            result.append(temp_dict)
    return result


# def _validate_vertex(vertex_id: str, props: object) -> dict[str, Any]: ...


# def _validate_config_value(key: str, value: object) -> None: ...
