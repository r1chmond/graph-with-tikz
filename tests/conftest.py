import tempfile
from collections.abc import Generator

import pytest


@pytest.fixture
def test_dir() -> Generator[tempfile.TemporaryDirectory, None, None]:
    tmp_dir = tempfile.TemporaryDirectory()
    yield tmp_dir
    try:
        tmp_dir.cleanup()
    except (PermissionError, OSError) as e:
        pytest.fail(f"failed to clean up temp dir {e}")
