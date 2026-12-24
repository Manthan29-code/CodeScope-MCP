import logging
import os
import pytest
import config
from services import file_ops_service
from utils.error_handler import _log_tool_exception


# -------------------------------------------------------------
# Symlink handling in delete_one / move_one (ALLOW_SYMLINKS=true)
# -------------------------------------------------------------

@pytest.fixture
def symlinks_enabled(monkeypatch, write_enabled):
    monkeypatch.setattr(config, "ALLOW_SYMLINKS", True)
    (write_enabled / "data.txt").write_text("keep me\n", encoding="utf-8")
    return write_enabled


def _make_link(link_path, target):
    try:
        os.symlink(target, link_path)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"symlinks unavailable on this platform: {exc}")


def test_delete_one_removes_symlink_not_target(symlinks_enabled):
    root = symlinks_enabled
    _make_link(root / "old.txt", "data.txt")

    out = file_ops_service.delete_one(str(root), "old.txt")

    assert out.file_path == "old.txt"
    assert out.deleted is True
    assert out.size_bytes == 0
    assert not os.path.lexists(root / "old.txt")
    assert (root / "data.txt").read_text(encoding="utf-8") == "keep me\n"


def test_delete_one_removes_dangling_symlink(symlinks_enabled):
    root = symlinks_enabled
    _make_link(root / "dangling.txt", "missing.txt")

    out = file_ops_service.delete_one(str(root), "dangling.txt")

    assert out.file_path == "dangling.txt"
    assert not os.path.lexists(root / "dangling.txt")
    assert not (root / "missing.txt").exists()


def test_move_one_moves_symlink_not_target(symlinks_enabled):
    root = symlinks_enabled
    _make_link(root / "old.txt", "data.txt")

    out = file_ops_service.move_one(str(root), "old.txt", "new.txt")

    assert out.source_path == "old.txt"
    assert out.destination_path == "new.txt"
    assert not os.path.lexists(root / "old.txt")
    assert os.path.islink(root / "new.txt")
    assert os.readlink(root / "new.txt") == "data.txt"
    assert (root / "data.txt").read_text(encoding="utf-8") == "keep me\n"


def test_move_one_refuses_dangling_symlink_destination(symlinks_enabled):
    root = symlinks_enabled
    _make_link(root / "old.txt", "data.txt")
    _make_link(root / "new.txt", "missing.txt")

    with pytest.raises(FileExistsError):
        file_ops_service.move_one(str(root), "old.txt", "new.txt")

    # Nothing was created at the link's target location, and both links are untouched.
    assert not os.path.lexists(root / "missing.txt")
    assert os.readlink(root / "new.txt") == "missing.txt"
    assert os.readlink(root / "old.txt") == "data.txt"


def test_delete_one_protected_link_name_blocked(symlinks_enabled):
    root = symlinks_enabled
    _make_link(root / "id_rsa", "data.txt")

    with pytest.raises(Exception):
        file_ops_service.delete_one(str(root), "id_rsa")

    assert os.path.islink(root / "id_rsa")
    assert (root / "data.txt").read_text(encoding="utf-8") == "keep me\n"


# -------------------------------------------------------------
# Error-log argument bounding (non-string values)
# -------------------------------------------------------------

def test_log_bounds_list_argument(caplog):
    edits = [{"old_string": "a", "new_string": "x" * 1000} for _ in range(5)]
    edits_strings = ["x" * 1000 for _ in range(5)]

    with caplog.at_level(logging.WARNING, logger="codescope"):
        _log_tool_exception("edit_file", ValueError("bad edit"), {"edits": edits_strings})
        _log_tool_exception("edit_file", ValueError("bad edit"), {"edits": edits})

    assert len(caplog.records) == 2
    for record in caplog.records:
        message = record.getMessage()
        assert "x" * 200 not in message
        assert len(message) < 1500


def test_log_bounds_dict_argument(caplog):
    payload = {"key": "y" * 5000}

    with caplog.at_level(logging.WARNING, logger="codescope"):
        _log_tool_exception("write_file", ValueError("bad"), {"payload": payload})

    message = caplog.records[-1].getMessage()
    assert "y" * 200 not in message
    assert len(message) < 1500


def test_log_still_shows_short_arguments(caplog):
    with caplog.at_level(logging.WARNING, logger="codescope"):
        _log_tool_exception("read_file", ValueError("bad"), {"file_path": "src/app.py", "limit": 5})

    message = caplog.records[-1].getMessage()
    assert "src/app.py" in message
    assert "5" in message


def test_log_truncates_long_string_argument(caplog):
    with caplog.at_level(logging.WARNING, logger="codescope"):
        _log_tool_exception("write_file", ValueError("bad"), {"content": "z" * 150})

    message = caplog.records[-1].getMessage()
    assert "z" * 101 not in message
    assert "z" * 100 + "..." in message
