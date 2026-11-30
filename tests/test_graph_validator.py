import pytest

from app.graph_validator import _is_vertex_entry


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
