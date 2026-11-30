from typing import Any

import pytest

from app.exceptions import InvalidValueError
from app.graph_validator import _is_vertex_entry, _normalise_id


@pytest.mark.parametrize("keyword", ["orientation"])
def test_top_level_keyword_is_not_a_vertex_entry(keyword: str) -> None:
    assert not _is_vertex_entry(keyword)


@pytest.mark.parametrize("keyword", ["shapeFill", "shapeColor", "fontColor"])
def test_global_property_keyword_is_not_a_vertex_entry(keyword: str) -> None:
    assert not _is_vertex_entry(keyword)


@pytest.mark.parametrize(
    "key", ["idx", "1", "1.0", "node", "vertex", "orient", "orientation1", "shapefill"]
)
def test_ordinary_id_is_a_vertex_entry(key: str) -> None:
    assert _is_vertex_entry(key)


# normalise id tests
@pytest.mark.parametrize("value", [True, False])
def test_bool_id_is_rejected(value: bool) -> None:
    with pytest.raises(InvalidValueError, match="bool is not allowed"):
        _normalise_id(value, context="bool")


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_bad_float_id_is_rejected(value: float) -> None:
    with pytest.raises(
        InvalidValueError, match="bad arguments: NaN or Inf is not allowed"
    ):
        _normalise_id(value, context="bad arguments")


@pytest.mark.parametrize("value", ["", "  ", "\n", "\t", " \n\t "])
def test_empty_or_whitespace_strings_are_rejected(value: str) -> None:
    with pytest.raises(
        InvalidValueError, match="empty or whitespace string is not allowed"
    ):
        _normalise_id(value, context="empty")


@pytest.mark.parametrize("value", [None, [1, 2], {1: "a"}])
def test_invalid_arguments_are_rejected(value: Any) -> None:
    with pytest.raises(InvalidValueError, match="not allowed"):
        _normalise_id(value, context="")


@pytest.mark.parametrize(
    "value, expected",
    [
        (".", "."),
        ("idx", "idx"),
        ("a b", "ab"),
        (" c\nd\t", "cd"),
    ],
)
def test_str_id_is_normalised(value: str, expected: str) -> None:
    assert _normalise_id(value, context="") == expected


@pytest.mark.parametrize("value", [-1, 0, 42, 999])
def test_int_id_is_converted_to_str(value: str) -> None:
    assert _normalise_id(value, context="") == str(value)


@pytest.mark.parametrize("value", [-10.0, 0.00, 42.123, 999.999])
def test_float_id_is_converted_to_str(value: str) -> None:
    assert _normalise_id(value, context="") == str(value)


def test_int_and_float_ids_stay_distinct() -> None:
    int_id = _normalise_id(1, context="")
    float_id = _normalise_id(1.0, context="")
    assert int_id != float_id
