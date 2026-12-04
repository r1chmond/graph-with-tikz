from typing import Any

import pytest

from app.exceptions import InvalidKeywordError, InvalidValueError
from app.graph_validator import (
    _is_vertex_entry,
    _normalise_graph,
    _normalise_next,
    _normalise_value,
    _validate_next_entry,
    _validate_vertex,
    validate_graph_data,
)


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


def test_next_is_normalised() -> None:
    input_data = [
        {"id": " vertex1 ", "edge": " 10 "},
        {"id": "vertex1", "edge": 10},
        {"id": "vertex2", "edge": "20"},
    ]

    normalised = _normalise_next("idx", input_data)
    assert len(normalised) == 2
    assert normalised[0] == {"id": "vertex1", "edge": "10"}
    assert normalised[1] == {"id": "vertex2", "edge": "20"}


def test_next_handles_empty_list() -> None:
    assert _normalise_next("idx", []) == []


@pytest.mark.parametrize("next_data", [[{"id": "vertex1", "edge": True}]])
def test_next_rejects_invalid_values(next_data: Any) -> None:
    with pytest.raises(InvalidValueError, match="Invalid 'next' value at vertex: idx."):
        _normalise_next("idx", next_data)


@pytest.mark.parametrize("next_data", ["", "in valid"])
def test_next_rejects_strings_at_top(next_data: Any) -> None:
    with pytest.raises(InvalidValueError, match="Invalid 'next' value at vertex: idx."):
        _normalise_next("idx", next_data)


# ====================
# normalise graph tests
# ====================


def test_graph_is_normalised() -> None:
    input_graph = {
        "orientation": "td",
        1: {"label": "one", "type": "process", "next": [{"to": "2"}]},
        "1": {"label": "one", "type": "process", "next": [{"to": "2"}]},
    }
    normalised = _normalise_graph(input_graph)
    assert len(normalised) == 2
    assert 1 not in normalised


def test_vertex_next_is_normalised() -> None:
    input_graph = {
        "1": {"label": "one", "type": "process", "next": [{"id": "2"}, {"id": 2}]},
    }
    normalised = _normalise_graph(input_graph)
    assert len(normalised["1"]["next"]) == 1
    assert normalised["1"]["next"][0]["id"] == "2"


# ====================
# validate next entry tests
# ====================
def test_next_is_validated() -> None:
    input_next = [{"id": "1", "edge": "move"}]
    assert _validate_next_entry("id", input_next) is None  # type: ignore


def test_invalid_next_is_validated() -> None:
    input_next = [{"to": "1", "edge": "move"}]
    with pytest.raises(InvalidKeywordError, match="Invalid next keyword"):
        _validate_next_entry("id", input_next)


def test_next_where_id_starts_with_dummy_is_rejected() -> None:
    input_next = [{"id": "dummy1", "edge": "move"}]
    with pytest.raises(InvalidValueError, match="Invalid id name"):
        _validate_next_entry("id", input_next)


# ====================
# validate vertex tests
# ====================


def test_vertex_is_validated() -> None:
    input_vertex = {
        "label": "one",
        "type": "process",
        "fontColor": "blue",
        "shapeColor": "blue",
        "shapeFill": "blue",
        "next": [{"id": "2", "edge": "move"}],
    }
    assert _validate_vertex("1", input_vertex) is None  # type: ignore


def test_empty_vertex_is_validated() -> None:
    assert _validate_vertex("1", {}) is None  # type: ignore


def test_invalid_vertex_keyword_is_validated() -> None:
    input_vertex = {
        "key": "not valid",
        "label": "one",
        "next": [{"id": "2", "edge": "move"}],
    }
    with pytest.raises(InvalidKeywordError, match="Invalid vertex keyword"):
        _validate_vertex("1", input_vertex)


def test_invalid_vertex_value_is_validated() -> None:
    input_vertex = {
        "type": "rhombus",
        "next": [{"id": "2", "edge": "move"}],
    }
    with pytest.raises(InvalidValueError, match="Invalid config value"):
        _validate_vertex("1", input_vertex)


def test_user_id_with_the_reserved_prefix_is_rejected() -> None:
    input_next = {"dummy1": {"type": "process"}}
    with pytest.raises(InvalidValueError, match="Invalid id name"):
        _validate_vertex("dummy1", input_next["dummy1"])


# ====================
# validate graph tests
# ====================


def test_graph_data_is_validated() -> None:
    input_graph = {
        "orientation": "td",
        1: {"label": "one", "type": "process", "next": [{"id": "2"}]},
        "1": {"label": "one", "type": "process", "next": [{"id": "2"}]},
    }
    validated = validate_graph_data(input_graph)
    assert len(validated) == 2


@pytest.mark.parametrize("data", [{"key": "invalid"}, {"key": []}, {"key": 1}])
def test_graph_data_with_invalid_vertex_value(data: object) -> None:
    with pytest.raises(InvalidValueError, match="Invalid vertex value."):
        validate_graph_data(data)


def test_graph_data_with_invalid_vertex_prop_keyword() -> None:
    input_graph = {"v1": {"key": "invalid"}}
    with pytest.raises(InvalidKeywordError, match="Invalid vertex keyword"):
        validate_graph_data(input_graph)


def test_graph_data_with_invalid_vertex_next_value() -> None:
    input_graph = {"v1": {"next": "invalid"}}
    with pytest.raises(InvalidValueError, match="Invalid 'next' value"):
        validate_graph_data(input_graph)


def test_graph_data_with_invalid_vertex_prop_value() -> None:
    input_graph = {"v1": {"type": "diamond"}}
    with pytest.raises(InvalidValueError, match="Invalid config value"):
        validate_graph_data(input_graph)
