# 🛠️ CodeScope MCP — Features & Core Tools Reference

This document contains the full breakdown of what CodeScope MCP solves, why it outperforms raw filesystem tools, and every MCP tool it provides.

---

## 💡 What This Is About

When using AI coding assistants or LLM chat agents over MCP, granting raw filesystem access often leads to:
1. **Context Window Blowup**: Giant folders like `node_modules/`, `.git/`, `dist/`, or `.venv/` flooding prompt tokens.
2. **High Token Costs & Slow Responses**: Reading multi-megabyte files or large lock files (`package-lock.json`, `poetry.lock`).
3. **Binary Corruption**: Unintended dumping of binary or compiled files (`.pyc`, images, `.exe`, `.so`) into text prompts.
4. **Security Vulnerabilities**: Path traversal attacks (e.g. `../../../../etc/passwd` or accessing sensitive files outside project roots).

**CodeScope MCP** bridges this gap. It provides a standardized MCP server built on **FastMCP** with **Streamable HTTP** that delivers smart, token-efficient, `.gitignore`-aware file reading, fast code/regex search, and metadata analysis.

---

## 🚀 Why You Should Use It

| Feature / Problem | Raw Filesystem Tools | CodeScope MCP |
| :--- | :--- | :--- |
| **Context Consumption** | Dumps thousands of irrelevant files | `.gitignore` aware + built-in fallback ignore lists |
| **File Reading Strategy** | Reads whole files blindly | Line-by-line pagination (`offset`/`limit`) & batch reads |
| **Search Capabilities** | Slow or nonexistent grep | High-speed content & filename search with pagination |
| **Binary File Protection** | Crashes or spits corrupted ASCII | Automatic binary detection & safe refusal |
| **Security Containment** | Risks root escaping | Strict path resolution & traversal protection |
| **Token Estimation** | None | Real-time token estimates before reading |
| **Modern Transport** | Stdio or legacy SSE | **Streamable HTTP** (FastMCP 2.x standard) |

---

## 🛠️ What It Does (Core Tools)

CodeScope provides a progressive, token-conscious toolset for codebase exploration, code search, and safe write operations:

### 📖 Read Tools (Always Available)

#### 1. `list_directory_tree`
Generates a hierarchical directory tree starting from the project root.
- **Ignore Filtering**: Filters out `.git`, `node_modules`, `.venv`, `.next`, cache files, and custom `.gitignore` patterns.
- **Controls**: Supports `max_depth` limits and toggling hidden files (`include_hidden`).
- **Token Hints**: Supplies file sizes and token estimates per file directly inside the tree nodes.

#### 2. `search_files`
Performs fast search across file contents or filenames.
- **Search Modes**: `content` (grep search within file contents) or `filename` (find files by name).
- **Filters & Regex**: Supports regular expressions (`regex=True` with timeout guard), glob file patterns (e.g. `*.py`, `*.ts`), and case sensitivity.
- **Pagination**: Includes `offset` and `max_results` (with `has_more` flag) to prevent prompt overflows.

#### 3. `get_file_metadata`
Inspects file properties without consuming context on the file body.
- Returns file size in bytes, ISO 8601 last modified timestamp, detected programming language/format, binary status, and rough token estimate.

#### 4. `read_file`
Safely reads text file contents with built-in safeguards.
- **Pagination**: Supports 0-indexed line `offset` and `limit` to read chunks of large files.
- **Content Hash**: Returns `content_hash` (SHA-256) of the entire file, usable as `expected_hash` in subsequent write/edit calls to prevent clobbering concurrent edits.
- **Safety**: Automatically rejects binary files and enforces maximum file size and line caps.

#### 5. `read_multiple_files`
Batch file retrieval utility to fetch multiple files in a single MCP tool call.
- Reduces network round-trips and conversational turns when pulling code references found via search.

---

### ✍️ Write & Edit Tools (Opt-in via `ENABLE_WRITE_TOOLS=true`)

Write tools are disabled by default. When enabled, they operate under strict allowlist containment, atomic write safety, style preservation, and staleness verification:

#### 6. `write_file`
Creates a new file or completely overwrites an existing file.
- **Safety**: Requires `overwrite=True` to replace an existing file.
- **Style Preservation**: Overwrites preserve the existing file's encoding, BOM, and line endings (CRLF/LF).
- **Staleness Check**: Supports `expected_hash` to verify file state before writing.
- **Dry Run**: Supports `dry_run=True` to preview unified diffs without modifying disk.

#### 7. `edit_file`
Applies sequential exact-match string replacements to an existing file.
- **Precise**: Matches exact strings (including indentation and line breaks).
- **Sequential**: Edits apply in order, each operating on the result of previous edits in memory before atomic disk write.
- **Safety**: Fails atomically if any `old_string` is not found or ambiguous (unless `replace_all=True`).

#### 8. `delete_file`
Permanently deletes a single file within the allowed project root.
- Rejects directories, protected files, and ignored paths.

#### 9. `move_file`
Moves or renames a single file.
- Does not overwrite existing destination files (supports Windows case-only renames).
- Supports `create_parents=True` to create destination directories on demand.

#### 10. `copy_file`
Copies a single file within the project.
- Atomic copy via temporary files; does not overwrite existing files.

#### 11. `replace_in_files`
Safely performs bulk search-and-replace across multiple files.
- **Workflow**: Preview first with `dry_run=True` (default), then execute with `dry_run=False` and `expected_replacements` set to the previewed count.
- **Regex & Captures**: Supports regex back-references (e.g. `\1`) or literal string replacement.
- **Protection**: Excludes binary files, protected paths, and mixed-line-ending files automatically.

---

### 🌿 Git Integration Tools (Opt-in via `ENABLE_GIT_TOOLS=true`)

Provides safe Git version control operations directly over MCP:
- **Read Tools (no approval needed)**:
  - `git_status`: Inspect current branch, tracking branch, ahead/behind commits, and changed or untracked files.
  - `git_diff`: View working tree or staged diffs, or diff against a base revision (with line capping).
  - `git_log`: Review commit history (hash, author, date, message).
  - `git_show`: Inspect full details and patch for any commit.
  - `git_branch_list` (aliases: `git_list_branches`, `git_branches`): List local branches and identify the active branch.
- **Low-Write Tools (requires `ENABLE_WRITE_TOOLS=true`)**:
  - `git_branch_create` (alias: `git_create_branch`): Create a new branch (optionally checking it out).
  - `git_switch` (alias: `git_checkout`): Switch between branches (strictly blocked if tracked working tree has uncommitted modifications).
- **Dangerous Gated Tools (requires human approval)**:
  - `git_merge`: Merge a branch into the current branch (automatically aborts and rolls back cleanly on merge conflicts).
  - `git_revert`: Revert a specific commit by creating an inverse commit.
  - `git_restore`: Discard uncommitted modifications in specified files, resetting them to HEAD.
  - `git_commit`: Stage changes and create a permanent git commit in the repository. Preserves Human-in-the-Loop Git Integrity: signs commits under your author identity (`user.name`, `user.email`), automatically filters out protected paths (`.env`, keys), and prevents intermediate dirty micro-commits while the AI iterates.
  - `git_push`: Publish commits from the active branch to a remote repository (e.g. GitHub) using safe, non-force push. Shows outgoing commit preview prior to authorization.
  - **Recovery Protection**: Dangerous operations save an emergency recovery ref under `refs/codescope/backup/` prior to execution.
  - **Confirmation Gate**: Layer 2 client elicitation (`ctx.elicit()`) or Layer 3 out-of-band console approval code via `confirm_action(action_id, approval_code)`.

---

### 🛡️ Automated Verification Tools (Opt-in via `ENABLE_VERIFICATION_TOOLS=true`)

Enables AI agents to execute pre-approved lint, build, and test checks without permitting arbitrary shell command execution:
- **`list_checks`**: Discover allowed verification checks defined in `.codescope.toml` or auto-detected from project files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`).
- **`run_check`**: Execute a single configured check by name (e.g. `lint`, `test`, or `build`). Returns pass/fail status, duration, and output tail.
- **`run_all_checks`**: Execute multiple or all configured checks in sequence (supports `stop_on_failure=True`).
- **Integrated Write Verification**: Write tools (`write_file`, `edit_file`) accept an optional `verify=["lint", "test"]` argument to run checks automatically after changes.
- **Security**: The LLM can never provide shell strings or raw commands. Check definitions come strictly from `.codescope.toml` (which is protected against AI modification).
