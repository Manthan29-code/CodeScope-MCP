from pathlib import Path
from typing import Optional
from core.path_security import resolve_and_verify
from core.ignore_manager import IgnoreManager
from core.token_estimator import estimate_file_tokens
from models.schemas import TreeNode, ListDirectoryOutput

# Upper bound on the number of nodes (files and directories) in one tree response.
MAX_TREE_NODES: int = 5000


def _dir_identity(path: Path) -> Optional[str]:
    """
    Returns the resolved path of a directory, used to recognise a directory that
    was already entered through a symlink cycle. Returns None if it cannot be resolved.
    """
    try:
        return str(path.resolve())
    except (OSError, RuntimeError):
        return None


def build_tree(
    project_path: str,
    max_depth: Optional[int] = None,
    include_hidden: bool = False
) -> ListDirectoryOutput:
    root_path = resolve_and_verify(project_path, "")
    ignore_mgr = IgnoreManager.get_for_project(root_path)

    total_files = 0
    total_dirs = 0
    node_count = 0
    truncated = False

    # Resolved directories already entered. Stops symlink cycles from recursing forever.
    visited: set = set()
    root_key = _dir_identity(root_path)
    if root_key is not None:
        visited.add(root_key)

    def traverse(current_path: Path, current_depth: int) -> TreeNode:
        nonlocal total_files, total_dirs, node_count, truncated

        rel_path_str = str(current_path.relative_to(root_path)).replace("\\", "/")
        if rel_path_str == ".":
            rel_path_str = ""

        node = TreeNode(
            name=current_path.name if rel_path_str != "" else root_path.name,
            path=rel_path_str,
            type="directory",
            children=[]
        )
        total_dirs += 1
        node_count += 1

        if max_depth is not None and current_depth >= max_depth:
            return node

        try:
            entries = sorted(list(current_path.iterdir()), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return node

        for entry in entries:
            name = entry.name
            if not include_hidden and name.startswith("."):
                continue

            entry_rel_str = str(entry.relative_to(root_path)).replace("\\", "/")

            if entry.is_dir():
                if ignore_mgr.is_ignored(entry_rel_str, is_dir=True):
                    continue
                if node_count >= MAX_TREE_NODES:
                    truncated = True
                    break
                key = _dir_identity(entry)
                if key is None or key in visited:
                    continue
                visited.add(key)
                child_node = traverse(entry, current_depth + 1)
                node.children.append(child_node)
            elif entry.is_file():
                if ignore_mgr.is_ignored(entry_rel_str, is_dir=False):
                    continue
                if node_count >= MAX_TREE_NODES:
                    truncated = True
                    break
                try:
                    size = entry.stat().st_size
                except OSError:
                    size = 0

                tokens = estimate_file_tokens(entry, size)
                file_node = TreeNode(
                    name=name,
                    path=entry_rel_str,
                    type="file",
                    size_bytes=size,
                    token_estimate=tokens
                )
                node.children.append(file_node)
                node_count += 1
                total_files += 1

        return node

    tree_root = traverse(root_path, 0)
    return ListDirectoryOutput(
        project_path=str(root_path),
        tree=tree_root,
        total_files=total_files,
        total_directories=total_dirs,
        truncated=truncated,
    )
