import pytest
import config
from services import search_service
from services import read_service
from services import tree_service
from services.search_service import search
from services.read_service import read_one, read_many
from services.tree_service import build_tree


def _symlink_dir_or_skip(link, target):
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are not available on this platform")


def _collect_paths(node, out):
    out.append(node.path)
    for child in node.children or []:
        _collect_paths(child, out)
    return out


def _count_nodes(node):
    return 1 + sum(_count_nodes(c) for c in (node.children or []))


# --- C12: symlink cycles terminate and each file is reported once ---

def test_search_terminates_on_directory_symlink_cycle(project):
    _symlink_dir_or_skip(project / "loop_a", ".")
    _symlink_dir_or_skip(project / "loop_b", ".")

    res = search(str(project), query="def main", search_type="content")

    assert [m.file_path for m in res.matches] == ["src/app.py"]


def test_tree_terminates_on_directory_symlink_cycle(project):
    _symlink_dir_or_skip(project / "loop_a", ".")
    _symlink_dir_or_skip(project / "loop_b", ".")

    out = build_tree(str(project))

    paths = _collect_paths(out.tree, [])
    assert paths.count("src/app.py") == 1
    assert not any(p.startswith("loop_") for p in paths)


# --- C19: regex timeouts and the time budget are reported, not silent ---

def test_regex_timeout_is_reported_in_result(project, monkeypatch):
    pytest.importorskip("regex")
    monkeypatch.setattr(config, "REGEX_TIMEOUT_SECONDS", 0.05)
    (project / "patho.txt").write_text("a" * 40 + "!\n")
    (project / "plain.txt").write_text("needle\n")

    res = search(str(project), query="(a|aa)+$", search_type="content", regex=True)

    assert res.partial is True
    assert res.timed_out_files == ["patho.txt"]


def test_search_time_budget_marks_result_partial(project, monkeypatch):
    monkeypatch.setattr(search_service, "SEARCH_TIME_BUDGET_SECONDS", -1.0)

    res = search(str(project), query="old_name", search_type="content")

    assert res.partial is True
    assert res.matches == []


def test_complete_search_is_not_marked_partial(project):
    res = search(str(project), query="old_name", search_type="content")

    assert res.partial is False
    assert res.timed_out_files == []


# --- C28: max_results validated and clamped; pagination terminates ---

def test_max_results_below_one_is_rejected(project):
    for bad in (0, -1):
        with pytest.raises(ValueError):
            search(str(project), query="old_name", max_results=bad)


def test_max_results_is_clamped_to_cap(project, monkeypatch):
    (project / "many.txt").write_text("needle\n" * 5)
    monkeypatch.setattr(search_service, "SEARCH_MAX_RESULTS_CAP", 2)

    res = search(str(project), query="needle", search_type="content", max_results=10**9)

    assert len(res.matches) == 2
    assert res.has_more is True


def test_offset_advancing_loop_terminates_and_covers_all_matches(project):
    (project / "many.txt").write_text("needle\n" * 5)

    seen = []
    offset = 0
    for _ in range(20):
        res = search(str(project), query="needle", search_type="content", max_results=2, offset=offset)
        seen.extend(res.matches)
        if not res.has_more:
            break
        offset += 2
    else:
        pytest.fail("pagination did not terminate")

    assert len(seen) == 5


# --- C48: literal filename search does not treat glob metacharacters as wildcards ---

def test_filename_search_treats_question_mark_literally(project):
    try:
        (project / "test?.py").write_text("x\n")
    except OSError:
        pytest.skip("filename with '?' is not available on this platform")
    (project / "test1.py").write_text("x\n")

    res = search(str(project), query="test?", search_type="filename", regex=False)

    assert [m.file_path for m in res.matches] == ["test?.py"]


def test_filename_search_treats_star_literally(project):
    res = search(str(project), query="*", search_type="filename", regex=False)

    assert res.matches == []


# --- C50: tree output is bounded and reports truncation ---

def test_tree_node_cap_sets_truncated(project, monkeypatch):
    monkeypatch.setattr(tree_service, "MAX_TREE_NODES", 3)

    out = build_tree(str(project))

    assert out.truncated is True
    assert _count_nodes(out.tree) <= 3


def test_tree_not_truncated_under_default_cap(project):
    out = build_tree(str(project))

    assert out.truncated is False


# --- C22: read limits clamped; read_multiple_files file-count cap ---

def test_read_limit_is_clamped_to_max_lines_per_read(project, monkeypatch):
    monkeypatch.setattr(config, "MAX_LINES_PER_READ", 2)
    (project / "long.txt").write_text("".join(f"line{i}\n" for i in range(10)))

    out = read_one(str(project), "long.txt", limit=10**9)

    assert out.error is None
    assert out.end_line == 2
    assert out.truncated is True


def test_read_zero_or_negative_limit_is_an_error(project):
    for bad in (0, -5):
        out = read_one(str(project), "src/app.py", limit=bad)
        assert out.error


def test_read_many_rejects_more_files_than_cap(project, monkeypatch):
    monkeypatch.setattr(read_service, "MAX_FILES_PER_READ_MANY", 2)

    with pytest.raises(ValueError):
        read_many(str(project), ["src/app.py", "src/util.py", "README.md"])


def test_read_many_accepts_files_up_to_cap(project, monkeypatch):
    monkeypatch.setattr(read_service, "MAX_FILES_PER_READ_MANY", 2)

    out = read_many(str(project), ["src/app.py", "src/util.py"])

    assert len(out.results) == 2
