from typing import Any

import pytest

from app.exceptions import InvalidValueError
from app.graph_validator import _is_vertex_entry, _normalise_value, _normalise_next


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


# ====================
# normalise id tests
# ====================
@pytest.mark.parametrize("value", [True, False])
def test_bool_id_is_rejected(value: bool) -> None:
    with pytest.raises(InvalidValueError, match="bool is not allowed"):
        _normalise_value(value, context="bool")


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_bad_float_id_is_rejected(value: float) -> None:
    with pytest.raises(
        InvalidValueError, match="bad arguments: NaN or Inf is not allowed"
    ):
        _normalise_value(value, context="bad arguments")


@pytest.mark.parametrize("value", ["", "  ", "\n", "\t", " \n\t "])
def test_empty_or_whitespace_strings_are_rejected(value: str) -> None:
    with pytest.raises(
        InvalidValueError, match="empty or whitespace string is not allowed"
    ):
        _normalise_value(value, context="empty")


@pytest.mark.parametrize("value", [None, [1, 2], {1: "a"}])
def test_invalid_arguments_are_rejected(value: Any) -> None:
    with pytest.raises(InvalidValueError, match="not allowed"):
        _normalise_value(value, context="")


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
    assert _normalise_value(value, context="") == expected


@pytest.mark.parametrize("value", [-1, 0, 42, 999])
def test_int_id_is_converted_to_str(value: str) -> None:
    assert _normalise_value(value, context="") == str(value)


@pytest.mark.parametrize("value", [-10.0, 0.00, 42.123, 999.999])
def test_float_id_is_converted_to_str(value: str) -> None:
    assert _normalise_value(value, context="") == str(value)


def test_int_and_float_ids_stay_distinct() -> None:
    int_id = _normalise_value(1, context="")
    float_id = _normalise_value(1.0, context="")
    assert int_id != float_id


# ====================
# normalise next tests
# ====================

DICT = {"idx": {"label": "v1", "next": [{"id": 2, "edge": 1}]}}


def test_next_is_normalised() -> None:
    input_data = {
        "next": [
            {"to": " vertex1 ", "weight": " 10 "},
            {"to": "vertex1", "weight": 10},
            {"to": "vertex2", "weight": "20"},
        ]
    }

    normalised = _normalise_next("idx", input_data)
    assert len(normalised) == 2
    assert normalised[0] == {"to": "vertex1", "weight": "10"}
    assert normalised[1] == {"to": "vertex2", "weight": "20"}


def test_next_handles_empty_dict() -> None:
    assert _normalise_next("idx", {}) == []


def test_next_handles_missing_next_key() -> None:
    assert _normalise_next("idx", {"other": "data"}) == []


def test_next_handles_non_dict() -> None:
    assert _normalise_next("idx", "not a dict") == []


def test_next_rejects_invalid_values() -> None:
    input_data = {"next": [{"to": "vertex1", "weight": True}]}
    with pytest.raises(InvalidValueError, match="Invalid 'next' value at vertex: idx"):
        _normalise_next("idx", input_data)
