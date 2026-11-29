import os
import tempfile
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, NoReturn, Self
from unittest.mock import patch

import pytest

from app.exceptions import FileFormatError, ValidationError
from app.file_handler import read, write

JSON_DATA = """ {
"orientation": "td",
"idx1": {
    "label": "start",
    "type": "terminator",
    "next": [
        {
            "id": "idx2",
            "edge": "edge"
        },
        {
            "id": "idx3",
            "edge": "desc"
        }
    ]
},
"idx2": {
    "label": "go",
    "type": "process",
    "next": [
        {
            "id": "idx3"
        }
        ] 
        } 
        }"""


def test_read_returns_file_content(
    test_dir: TemporaryDirectory,
) -> None:
    original_data = write_file(test_dir, "file.json", JSON_DATA)
    file_path = os.path.join(test_dir.name, "file.json")
    data = read(file_path)
    assert data is not None
    assert isinstance(data, str)
    assert data == original_data


def test_read_preserves_non_ascii_text(test_dir: TemporaryDirectory) -> None:
    original_data = write_file(test_dir, "file.json", "✅")
    file_path = os.path.join(test_dir.name, "file.json")
    data = read(file_path)
    assert data is not None
    assert isinstance(data, str)
    assert data == original_data


def test_read_nonexistent_file_raises_file_not_found_error() -> None:
    with pytest.raises(FileNotFoundError):
        read("nonexistent.json")


def test_non_permitted_read_raises_permission_error() -> None:
    with (
        patch(
            "app.file_handler.Path.read_text",
            side_effect=PermissionError("Error occurred while reading file."),
        ),
        pytest.raises(PermissionError),
    ):
        read("file.json")


def test_read_invalid_utf8_raises_file_format_error_naming_the_path() -> None:
    with (
        patch(
            "app.file_handler.Path.read_text",
            side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "invalid start byte"),
        ),
        pytest.raises(FileFormatError, match=r"file.json"),
    ):
        read("file.json")


def test_file_format_error_is_validation_error() -> None:
    assert issubclass(FileFormatError, ValidationError)


def test_file_format_error_chains_the_unicode_decode_error() -> None:
    with (
        patch(
            "app.file_handler.Path.read_text",
            side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "invalid start byte"),
        ),
        pytest.raises(FileFormatError, match=r"file.json") as exc,
    ):
        read("file.json")
    assert isinstance(exc.value.__cause__, UnicodeDecodeError)


def test_read_malformed_file_raises_os_error() -> None:
    with (
        patch(
            "app.file_handler.Path.read_text",
            side_effect=OSError("Error occurred while reading file."),
        ),
        pytest.raises(OSError),
    ):
        read("file.json")


def test_file_is_created_in_the_target_directory(
    test_dir: TemporaryDirectory,
) -> None:
    content = "Some content"
    file_path = os.path.join(test_dir.name, "new_file.tex")
    write(file_path, content)

    file_content = read_file(test_dir, "new_file.tex")
    assert os.path.exists(file_path)
    assert file_content == content
    assert os.listdir(test_dir.name) == ["new_file.tex"]


def test_write_overwrites_existing_file(
    test_dir: TemporaryDirectory,
) -> None:
    _ = write_file(test_dir, "existing.tex", "Some content")
    file_path = os.path.join(test_dir.name, "existing.tex")

    assert os.path.exists(file_path) is True

    new_content = "new content"
    write(file_path, new_content)

    with open(file_path, "r", encoding="utf-8") as file:
        file_content = file.read()

    assert file_content == new_content


def test_write_preserves_non_ascii_text(test_dir: TemporaryDirectory) -> None:
    content = "✅"
    file_path = os.path.join(test_dir.name, "new_file.tex")
    write(file_path, content)

    with open(file_path, "r", encoding="utf-8") as file:
        file_content = file.read()
    assert os.path.exists(file_path) is True
    assert file_content == content


def test_failed_fdopen_reraises_original_error_and_creates_no_target(
    test_dir: TemporaryDirectory,
) -> None:
    file_path = os.path.join(test_dir.name, "file.json")
    injected_error = OSError("fdopen failed")
    with (
        patch(
            "app.file_handler.os.fdopen",
            side_effect=injected_error,
        ),
        pytest.raises(OSError) as exc,
    ):
        write(file_path, "some code")

    assert exc.value is injected_error
    assert not os.path.exists(file_path)


def test_write_to_nonexistent_directory_raises_not_found_error(
    test_dir: TemporaryDirectory,
) -> None:
    non_existent_path = os.path.join(test_dir.name, "missing", "file.json")
    with pytest.raises(FileNotFoundError) as exc_info:
        write(non_existent_path, "some code")

    assert not os.path.exists(exc_info.value.filename)
    assert os.listdir(test_dir.name) == []


def test_failed_fdopen_leaves_no_temp_file_and_closes_descriptor(
    test_dir: TemporaryDirectory,
) -> None:

    real_mkstemp = tempfile.mkstemp
    calls: list[tuple[int, str]] = []

    def spying_mkstemp(*args: Any, **kwargs: Any) -> tuple[int, str]:
        result = real_mkstemp(*args, **kwargs)
        calls.append(result)
        return result

    file_path = os.path.join(test_dir.name, "file.json")
    with (
        patch(
            "app.file_handler.os.fdopen",
            side_effect=OSError,
        ),
        patch("app.file_handler.tempfile.mkstemp", side_effect=spying_mkstemp),
        pytest.raises(OSError),
    ):
        write(file_path, "some code")

    assert len(calls) == 1

    fd, temp_name = calls[0]

    assert not os.path.exists(temp_name)
    with pytest.raises(OSError):
        os.fstat(fd)


def test_temp_file_is_created_in_the_target_directory(
    test_dir: TemporaryDirectory,
) -> None:
    real_mkstemp = tempfile.mkstemp
    calls: list[tuple[int, str]] = []

    def spying_mkstemp(*args: Any, **kwargs: Any) -> tuple[int, str]:
        result = real_mkstemp(*args, **kwargs)
        calls.append(result)
        return result

    file_path = os.path.join(test_dir.name, "file.json")
    with patch("app.file_handler.tempfile.mkstemp", side_effect=spying_mkstemp):
        write(file_path, "some code")

    assert len(calls) == 1
    _, temp_name = calls[0]
    assert os.path.samefile(Path(temp_name).parent, test_dir.name)
    assert os.listdir(test_dir.name) == ["file.json"]


def test_failed_file_write_reraises_original_error_and_leaves_no_temp_file(
    test_dir: TemporaryDirectory,
) -> None:
    file_path = os.path.join(test_dir.name, "file.json")
    injected_error = OSError("full disk")
    real_fdopen = os.fdopen

    def failing_write(*args: Any, **kwargs: Any) -> _FailingWriteFile:
        return _FailingWriteFile(real_fdopen(*args, **kwargs), injected_error)

    with (
        patch("app.file_handler.os.fdopen", side_effect=failing_write),
        pytest.raises(OSError) as exc_info,
    ):
        write(file_path, "some code")

    assert exc_info.value is injected_error
    assert os.listdir(test_dir.name) == []


def test_failed_replace_leaves_existing_file_unchanged(
    test_dir: TemporaryDirectory,
) -> None:
    original_data = write_file(test_dir, "file.json", "✅")
    file_path = os.path.join(test_dir.name, "file.json")

    with (
        patch(
            "app.file_handler.os.replace", side_effect=OSError("replace failed")
        ) as mock_replace,
        pytest.raises(OSError, match="replace failed"),
    ):
        write(file_path, "some code")

    mock_replace.assert_called_once()
    assert os.listdir(test_dir.name) == ["file.json"]
    file_content = read_file(test_dir, "file.json")
    assert file_content == original_data


def test_keyboard_interrupt_during_write_leaves_no_temp_file(
    test_dir: TemporaryDirectory,
) -> None:
    file_path = os.path.join(test_dir.name, "file.json")
    with (
        patch(
            "app.file_handler.os.replace",
            side_effect=KeyboardInterrupt("keyboard interrupt"),
        ) as mock_replace,
        pytest.raises(KeyboardInterrupt, match="keyboard interrupt"),
    ):
        write(file_path, "some code")
    mock_replace.assert_called_once()
    assert os.listdir(test_dir.name) == []


def test_failed_unlink_does_not_mask_original_error(
    test_dir: TemporaryDirectory,
) -> None:
    file_path = os.path.join(test_dir.name, "file.json")
    with (
        patch(
            "app.file_handler.os.replace",
            side_effect=KeyboardInterrupt("keyboard interrupt"),
        ) as mock_replace,
        patch("app.file_handler.os.unlink", side_effect=OSError) as mock_unlink,
        pytest.raises(KeyboardInterrupt, match="keyboard interrupt"),
    ):
        write(file_path, "some code")

    mock_replace.assert_called_once()
    mock_unlink.assert_called_once()


def test_failed_close_does_not_mask_original_error(
    test_dir: TemporaryDirectory,
) -> None:
    file_path = os.path.join(test_dir.name, "file.json")
    with (
        patch(
            "app.file_handler.os.fdopen",
            side_effect=KeyboardInterrupt("keyboard interrupt"),
        ) as mock_fdopen,
        patch("app.file_handler.os.close", side_effect=OSError) as mock_close,
        pytest.raises(KeyboardInterrupt, match="keyboard interrupt"),
    ):
        write(file_path, "some code")

    mock_fdopen.assert_called_once()
    mock_close.assert_called_once()


def write_file(test_dir: TemporaryDirectory, file_name: str, content: str) -> str:
    file_path = os.path.join(test_dir.name, file_name)
    with open(file_path, "w", encoding="utf-8") as file:
        file.write(content)

    return content


def read_file(test_dir: TemporaryDirectory, file_name: str) -> str:
    file_path = os.path.join(test_dir.name, file_name)
    content = ""
    with open(file_path, "r", encoding="utf-8") as file:
        content = file.read()

    return content


class _FailingWriteFile:
    def __init__(self, real_file: Any, error: Exception) -> None:
        self._file = real_file
        self._error = error

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._file.close()

    def close(self) -> None:
        self._file.close()

    def write(self, content: str) -> NoReturn:
        raise self._error
