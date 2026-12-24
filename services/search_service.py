import fnmatch
import time
from pathlib import Path
from typing import List, Optional, Iterator
import config
from core.path_security import resolve_and_verify, is_within
from core.ignore_manager import IgnoreManager
from core.file_classifier import is_binary_file
from core.regex_utils import compile_pattern, safe_search, PatternError, RegexTimeoutError
from models.schemas import SearchMatch, SearchFilesOutput

# Upper bound on the number of matches returned in one page of search_files.
SEARCH_MAX_RESULTS_CAP: int = 500

# Wall-clock budget for one content search across all candidate files.
SEARCH_TIME_BUDGET_SECONDS: float = 60.0


def _dir_identity(path: Path) -> Optional[str]:
    """
    Returns the resolved path of a directory, used to recognise a directory that
    was already entered through a symlink cycle. Returns None if it cannot be resolved.
    """
    try:
        return str(path.resolve())
    except (OSError, RuntimeError):
        return None


def iter_searchable_files(
    project_root: Path,
    *,
    subpath: Optional[str] = None,
    file_pattern: Optional[str] = None
) -> Iterator[Path]:
    """
    Yields searchable non-ignored file paths within project_root (or subpath)
    that match file_pattern.
    """
    root_path = project_root.resolve()
    if subpath:
        start_dir = resolve_and_verify(str(root_path), subpath, check_read_roots=False)
        if not start_dir.is_dir():
            return
    else:
        start_dir = root_path

    ignore_mgr = IgnoreManager.get_for_project(root_path)

    # Resolved directories already entered. A directory is walked at most once,
    # so symlink cycles terminate and each file is yielded once.
    visited: set = set()
    start_key = _dir_identity(start_dir)
    if start_key is not None:
        visited.add(start_key)

    def _walk(current_dir: Path) -> Iterator[Path]:
        try:
            entries = sorted(list(current_dir.iterdir()), key=lambda p: p.name.lower())
        except (PermissionError, OSError):
            return

        for entry in entries:
            name = entry.name
            if name.startswith("."):
                continue

            try:
                rel_str = str(entry.relative_to(root_path)).replace("\\", "/")
            except ValueError:
                continue

            if entry.is_dir():
                if not ignore_mgr.is_ignored(rel_str, is_dir=True, allow_overrides=True):
                    key = _dir_identity(entry)
                    if key is not None and key not in visited:
                        visited.add(key)
                        yield from _walk(entry)
            elif entry.is_file():
                if not ignore_mgr.is_ignored(rel_str, is_dir=False, allow_overrides=True):
                    if file_pattern:
                        if fnmatch.fnmatch(name, file_pattern) or fnmatch.fnmatch(rel_str, file_pattern):
                            yield entry
                    else:
                        yield entry

    yield from _walk(start_dir)


def search(
    project_path: str,
    query: str,
    search_type: str = "content",
    file_pattern: Optional[str] = None,
    case_sensitive: bool = False,
    regex: bool = False,
    max_results: int = 50,
    offset: int = 0
) -> SearchFilesOutput:
    """
    Searches files in the project root by filename or full-text content with pagination and regex support.

    max_results must be at least 1 and is capped at SEARCH_MAX_RESULTS_CAP.
    A content search that is cut short by a regex timeout or by the time budget
    returns partial=True; files whose regex timed out are listed in timed_out_files.
    """
    if max_results < 1:
        raise ValueError(f"max_results must be at least 1 (got {max_results}).")
    max_results = min(max_results, SEARCH_MAX_RESULTS_CAP)
    if offset < 0:
        offset = 0

    if not query:
        return SearchFilesOutput(matches=[], total_matches=0, has_more=False)

    root_path = resolve_and_verify(project_path, "")

    all_matches: List[SearchMatch] = []
    timed_out_files: List[str] = []
    budget_exhausted = False

    # One match past the requested page is enough to answer has_more, so collection stops there.
    needed = offset + max_results + 1

    # Compile search pattern
    pattern = compile_pattern(query, regex_mode=regex, case_sensitive=case_sensitive)

    if search_type == "filename":
        for fpath in iter_searchable_files(root_path, file_pattern=file_pattern):
            if len(all_matches) >= needed:
                break
            rel_str = str(fpath.relative_to(root_path)).replace("\\", "/")
            name_str = fpath.name

            if regex:
                if safe_search(pattern, rel_str) or safe_search(pattern, name_str):
                    all_matches.append(SearchMatch(file_path=rel_str, line_number=None, snippet=None))
            else:
                query_check = query if case_sensitive else query.lower()
                name_check = name_str if case_sensitive else name_str.lower()
                rel_check = rel_str if case_sensitive else rel_str.lower()

                # Literal substring match only; glob metacharacters in the query are not interpreted.
                if query_check in name_check or query_check in rel_check:
                    all_matches.append(SearchMatch(file_path=rel_str, line_number=None, snippet=None))
    else:
        # Search content mode
        deadline = time.monotonic() + SEARCH_TIME_BUDGET_SECONDS
        for fpath in iter_searchable_files(root_path, file_pattern=file_pattern):
            if len(all_matches) >= needed:
                break
            if time.monotonic() > deadline:
                budget_exhausted = True
                break

            rel_str = str(fpath.relative_to(root_path)).replace("\\", "/")
            try:
                if fpath.stat().st_size > config.MAX_FILE_SIZE_BYTES:
                    continue
                if is_binary_file(fpath):
                    continue

                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    for line_idx, line in enumerate(f, start=1):
                        if time.monotonic() > deadline:
                            budget_exhausted = True
                            break
                        try:
                            hit = safe_search(pattern, line)
                        except RegexTimeoutError:
                            timed_out_files.append(rel_str)
                            break
                        if not hit:
                            continue
                        snippet_text = line.strip()
                        if len(snippet_text) > 300:
                            snippet_text = snippet_text[:300] + "..."
                        all_matches.append(
                            SearchMatch(
                                file_path=rel_str,
                                line_number=line_idx,
                                snippet=snippet_text
                            )
                        )
                        if len(all_matches) >= needed:
                            break
            except OSError:
                continue

    # Apply pagination
    page_matches = all_matches[offset : offset + max_results]
    has_more = len(all_matches) > offset + max_results

    return SearchFilesOutput(
        matches=page_matches,
        total_matches=len(page_matches),
        has_more=has_more,
        partial=bool(timed_out_files) or budget_exhausted,
        timed_out_files=timed_out_files,
    )
