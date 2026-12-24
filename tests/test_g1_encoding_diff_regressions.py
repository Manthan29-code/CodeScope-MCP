import chardet
import pytest
from core import diff_utils, write_guard
from models.schemas import EditOperation
from services import edit_service, replace_service, search_service


# C27: non-UTF-8 edits must not replace undecodable bytes with U+FFFD.

def test_edit_refuses_non_utf8_file_with_undecodable_bytes(write_enabled, monkeypatch):
    raw = b"alpha\n\xff bad\nbeta\n"
    target = write_enabled / "legacy.txt"
    target.write_bytes(raw)
    monkeypatch.setattr(chardet, "detect", lambda data: {"encoding": "gb18030", "confidence": 0.9})

    with pytest.raises(write_guard.WriteError):
        edit_service.edit_one(
            str(write_enabled),
            "legacy.txt",
            [EditOperation(old_string="beta", new_string="gamma")],
            dry_run=False,
        )
    assert target.read_bytes() == raw


def test_edit_round_trips_valid_non_utf8_file(write_enabled, monkeypatch):
    target = write_enabled / "legacy_ok.txt"
    target.write_bytes("alpha\n中文\nbeta\n".encode("gb18030"))
    monkeypatch.setattr(chardet, "detect", lambda data: {"encoding": "gb18030", "confidence": 0.9})

    edit_service.edit_one(
        str(write_enabled),
        "legacy_ok.txt",
        [EditOperation(old_string="beta", new_string="gamma")],
        dry_run=False,
    )
    assert target.read_bytes() == "alpha\n中文\ngamma\n".encode("gb18030")


# C29: trailing-newline-only changes must produce a non-empty diff.

def test_unified_diff_shows_removed_final_newline():
    diff = diff_utils.unified_diff("a\n", "a", "f.txt")
    assert "-a" in diff
    assert "+a" in diff
    assert diff_utils.NO_NEWLINE_MARKER in diff


def test_unified_diff_shows_added_final_newline():
    diff = diff_utils.unified_diff("a", "a\n", "f.txt")
    assert "-a" in diff
    assert "+a" in diff


# C38: replace_in_files must refuse NUL content, as write and edit do.

def test_replace_in_files_refuses_nul_replacement(write_enabled, tree_snapshot):
    before = tree_snapshot(write_enabled)

    with pytest.raises(write_guard.BinaryFileError):
        replace_service.replace_in_files(
            str(write_enabled),
            "old_name",
            "\x00",
            file_pattern="*.py",
            dry_run=False,
        )
    assert tree_snapshot(write_enabled) == before


# C47: content lines beginning with '--' or '++' must be counted.

def test_count_changed_lines_counts_removed_line_starting_with_double_dash():
    assert diff_utils.count_changed_lines("-- TODO\nSELECT 1\n", "SELECT 1\n") == (0, 1)


def test_count_changed_lines_counts_added_line_starting_with_double_plus():
    assert diff_utils.count_changed_lines("x\n", "x\n++ y\n") == (1, 0)


def test_count_changed_lines_counts_trailing_newline_change():
    assert diff_utils.count_changed_lines("a\n", "a") == (1, 1)


# C49: BOM-marked UTF-16 text must be searchable, not skipped as binary.

@pytest.mark.parametrize(
    "data",
    [
        b"\xff\xfe" + "needle in utf16\n".encode("utf-16-le"),
        b"\xfe\xff" + "needle in utf16\n".encode("utf-16-be"),
    ],
    ids=["utf16-le-bom", "utf16-be-bom"],
)
def test_search_finds_text_in_bom_marked_utf16(write_enabled, data):
    (write_enabled / "notes.txt").write_bytes(data)

    result = search_service.search(str(write_enabled), "needle", search_type="content")

    assert [(m.file_path, m.line_number) for m in result.matches] == [("notes.txt", 1)]
