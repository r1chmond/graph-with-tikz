import math
from typing import Any

from app.constants import (
    CONFIG,
    GLOBAL_PROP_KEYWORDS,
    NEXT_ENTRY_KEYWORDS,
    RESERVED_KEYWORDS,
    TOP_LEVEL_KEYWORDS,
    VERTEX_PROP_KEYWORDS,
)
from app.exceptions import InvalidJSONError, InvalidKeywordError, InvalidValueError


def validate_graph_data(data: object) -> dict[str, Any]:
    normalised_graph = _normalise_graph(data)
    for key, value in normalised_graph.items():
        if _is_vertex_entry(key):
            _validate_vertex(key, value)
        else:
            _validate_config_value(key, value)
    return normalised_graph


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

    if not isinstance(value, list):
        raise InvalidValueError(
            f"Invalid 'next' value at vertex: {vertex_id}. Expected a list but got {type(value).__name__}"
        )
    result: list[dict[str, str]] = []
    seen: set[tuple[tuple[str, str], ...]] = set()
    for connection in value:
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


def _normalise_graph(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise InvalidJSONError("Invalid data")
    result: dict[str, Any] = {}
    for key, val in data.items():
        normalised_key = _normalise_key(key, context=f"Invalid top level key {key}")
        normalised_val: str | dict[str, Any] = {}
        if not _is_vertex_entry(normalised_key):
            normalised_val = _normalise_value(
                val, context=f"Invalid top level val {val!r}"
            )
        else:
            if not isinstance(val, dict):
                raise InvalidValueError(
                    f"Invalid vertex value. Expected dict but got {type(val).__name__!r}"
                )
            vertex_props: dict[str, Any] = {}
            for v_key, v_val in val.items():
                normalised_v_key = _normalise_key(
                    v_key, context=f"Invalid vertex key {v_key}"
                )
                normalised_v_val: Any = None
                if v_key != "next":
                    normalised_v_val = _normalise_value(
                        v_val, context=f"Invalid vertex val {v_val}"
                    )
                else:
                    normalised_v_val = _normalise_next(key, v_val)
                vertex_props[normalised_v_key] = normalised_v_val
            normalised_val = vertex_props
        result[normalised_key] = normalised_val

    return result


def _validate_vertex(vertex_id: str, props: dict[str, Any]) -> None:
    for property, value in props.items():
        if (
            property not in VERTEX_PROP_KEYWORDS
            and property not in GLOBAL_PROP_KEYWORDS
        ):
            raise InvalidKeywordError(
                f"Invalid vertex keyword {property!r} at vertex: {vertex_id}"
            )
        if any(vertex_id.startswith(keyword) for keyword in RESERVED_KEYWORDS):
            raise InvalidValueError(
                f"Invalid id name: {vertex_id}. ID cannot start with a reserved keyword."
            )
        if property == "next":
            _validate_next_entry(vertex_id, value)
        elif property == "type":
            _validate_config_value("type", value)
        # maybe limit len of label and truncate it in normalise then check if
        # len of label is <= the limit here


def _validate_next_entry(vertex_id: str, value: list[dict[str, str]]) -> None:
    for connection in value:
        for key, val in connection.items():
            if key not in NEXT_ENTRY_KEYWORDS:
                raise InvalidKeywordError(
                    f"Invalid next keyword {key!r} at vertex: {vertex_id}"
                )
            if key == "id" and any(
                val.startswith(keyword) for keyword in RESERVED_KEYWORDS
            ):
                raise InvalidValueError(
                    f"Invalid id name: {val}. ID cannot start with a reserved keyword."
                )


def _validate_config_value(keyword: str, value: str) -> None:
    if value not in CONFIG[keyword]:
        raise InvalidValueError(f"Invalid config value: key:{keyword}, value: {value}")
