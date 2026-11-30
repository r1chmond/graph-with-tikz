import math

from app.constants import (
    GLOBAL_PROP_KEYWORDS,
    TOP_LEVEL_KEYWORDS,
)
from app.exceptions import InvalidValueError, ValidationError

# def validate_graph_data(data: object) -> dict[str, Any]: ...


def _is_vertex_entry(key: str) -> bool:
    return key not in GLOBAL_PROP_KEYWORDS and key not in TOP_LEVEL_KEYWORDS


def _normalise_id(value: object, *, context: str) -> str:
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
