<p align="center">
  <img src="assets/codescope-logo.svg" alt="CodeScope MCP Logo" width="140" />
</p>

# 🔭 CodeScope MCP

> **Intelligent, Token-Optimized Codebase Context MCP Server Built for Cloud Chat LLMs (Claude, ChatGPT, Gemini).**

CodeScope MCP provides cloud-based Chat LLM applications with controlled, intelligent, and context-efficient access to local codebases over the **Model Context Protocol (MCP)** using **Streamable HTTP transport**.

Instead of naively dumping entire folders or overwhelming context windows with garbage files (`node_modules`, `.venv`, binaries, lock files), CodeScope acts as a security and context firewall, offering a layered toolset for codebase exploration, code search, and file retrieval.

---

## 📑 Table of Contents

- [What This Is About](#-what-this-is-about)
- [Target Audience: Built for Cloud Chat LLMs (Not for AI IDEs)](#-target-audience-built-for-cloud-chat-llms-not-for-ai-ides)
- [Why You Should Use It](#-why-you-should-use-it)
- [What It Does (Core Tools)](#-what-it-does-core-tools)
- [Architecture Overview](#-architecture-overview)
- [System Flow & Layered Discovery](#-system-flow--layered-discovery)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation & Setup](#installation--setup)
  - [Environment Configuration](#environment-configuration)
  - [Configuration & Sizing Guide](CONFIGURATION_GUIDE.md)
  - [Running the Server](#running-the-server)
- [Working with Write Tools & AI Prompting](#-working-with-write-tools--ai-prompting)
- [Automated Verification & .codescope.toml Guide](#-automated-verification--codescopetoml-guide)
- [Exposing with ngrok (Remote / Cloud Setup)](#-exposing-with-ngrok-remote--cloud-setup)
- [Connecting to MCP Clients](#-connecting-to-mcp-clients)
  - [Remote Connectors Guide (Claude, ChatGPT, Gemini)](REMOTE_CONNECTORS_GUIDE.md)
- [Cross-Platform Support (macOS, Linux & Windows)](#-cross-platform-support-macos-linux--windows)
- [Security & Constraints](#-security--constraints)
- [Running Tests](#-running-tests)
- [License](#-license)


---

## 💡 What This Is About

When using AI coding assistants or LLM chat agents over MCP, granting raw filesystem access often leads to:
1. **Context Window Blowup**: Giant folders like `node_modules/`, `.git/`, `dist/`, or `.venv/` flooding prompt tokens.
2. **High Token Costs & Slow Responses**: Reading multi-megabyte files or large lock files (`package-lock.json`, `poetry.lock`).
3. **Binary Corruption**: Unintended dumping of binary or compiled files (`.pyc`, images, `.exe`, `.so`) into text prompts.
4. **Security Vulnerabilities**: Path traversal attacks (e.g. `../../../../etc/passwd` or accessing sensitive files outside project roots).

**CodeScope MCP** bridges this gap. It provides a standardized MCP server built on **FastMCP** with **Streamable HTTP** that delivers smart, token-efficient, `.gitignore`-aware file reading, fast code/regex search, and metadata analysis.

---

## 🎯 Target Audience: Built for Cloud Chat LLMs (Not for AI IDEs)

> [!IMPORTANT]
> **CodeScope MCP is made strictly for web-based Cloud Chat LLMs (Claude.ai, ChatGPT, and Google Gemini). There is NO point or meaning in using it with AI IDEs (such as Antigravity, Cursor, or Windsurf).**

### Why There Is No Meaning in Using CodeScope MCP with AI IDEs:
- **AI IDEs (Antigravity, Cursor, Windsurf, Copilot Workspace)**:
  These applications execute **directly on your host machine**. They already possess native, unrestricted operating system access to your filesystem, integrated terminals, git version control, live file watchers, and direct code editing in the workspace. Configuring an external HTTP MCP server like CodeScope in an AI IDE is **completely redundant and meaningless**, because the IDE already has direct access to read, search, and edit your local files natively.
- **Cloud Chat LLMs (Claude.ai, ChatGPT Web, Google Gemini Web)**:
  In sharp contrast, cloud chat web applications run in **remote, isolated data centers with zero access to your local machine**. By default, they are completely incapable of reading local files, searching code, or modifying files on your computer. Developers are normally forced to manually copy-paste snippets back and forth into chat prompts.

**CodeScope MCP is created solely to solve this limitation for Cloud Chat LLMs**:
By running CodeScope MCP locally on your machine and establishing a secure **ngrok tunnel** (`https://<subdomain>.ngrok-free.app/mcp`), you grant cloud Chat LLMs the ability to explore, read, search, and edit your local project directly from your browser chat window—protected by strict allowlists (`READ_ALLOWED_ROOTS` and `WRITE_ALLOWED_ROOTS`).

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
  - `git_commit`: Stage changes and create a permanent git commit in the repository. Preserves Human-in-the-Loop Git Integrity: commits under the repository's configured Git identity (`user.name`, `user.email`). Any of those values that Git does not have configured falls back to `CodeScope` / `codescope@localhost`. CodeScope does not sign commits itself; signing follows your Git configuration (for example `commit.gpgsign`). It also automatically filters out protected paths (`.env`, keys), and prevents intermediate dirty micro-commits while the AI iterates.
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


---

## 🏗️ Architecture Overview

The following Mermaid diagram illustrates the internal components and request flow of CodeScope MCP:

```mermaid
graph TD
    subgraph ClientLayer ["1. Client & Network Layer"]
        Client["AI Assistant / LLM Agent<br/>(Claude Desktop, Cursor, Custom Agent)"]
        Tunnel["ngrok Secure Tunnel<br/>(Public HTTPS URL)"]
        Client -->|Streamable HTTP / JSON-RPC| Tunnel
        Tunnel -->|Forward to Local Port 8000| Server["FastMCP Server<br/>(Streamable HTTP Transport)"]
    end

    subgraph ToolsLayer ["2. MCP Tools Interface"]
        Server --> T1["list_directory_tree"]
        Server --> T2["search_files"]
        Server --> T3["get_file_metadata"]
        Server --> T4["read_file"]
        Server --> T5["read_multiple_files"]
    end

    subgraph ServicesLayer ["3. Services Layer"]
        T1 --> TreeSvc["TreeService<br/>(tree_service.py)"]
        T2 --> SearchSvc["SearchService<br/>(search_service.py)"]
        T3 --> MetaSvc["MetadataService<br/>(metadata_service.py)"]
        T4 --> ReadSvc["ReadService<br/>(read_service.py)"]
        T5 --> ReadSvc
    end

    subgraph CoreLayer ["4. Core Security & Analysis"]
        TreeSvc & SearchSvc & ReadSvc & MetaSvc --> PathSec["PathSecurity<br/>(Containment & Symlink checks)"]
        TreeSvc & SearchSvc --> IgnoreMgr["IgnoreManager<br/>(pathspec + Default Fallbacks)"]
        ReadSvc & MetaSvc --> Classifier["FileClassifier<br/>(Binary check + Language map)"]
        ReadSvc & MetaSvc & TreeSvc --> TokenEst["TokenEstimator<br/>(Token count calculation)"]
    end

    subgraph StorageLayer ["5. Local Storage"]
        PathSec & ReadSvc & SearchSvc --> LocalFS["Local Project Filesystem"]
    end

    classDef client fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff;
    classDef tools fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef services fill:#8b5cf6,stroke:#6d28d9,stroke-width:2px,color:#fff;
    classDef core fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef storage fill:#64748b,stroke:#334155,stroke-width:2px,color:#fff;

    class Client,Tunnel,Server client;
    class T1,T2,T3,T4,T5 tools;
    class TreeSvc,SearchSvc,MetaSvc,ReadSvc services;
    class PathSec,IgnoreMgr,Classifier,TokenEst core;
    class LocalFS storage;
```

---

## 🔄 System Flow & Layered Discovery

To optimize context usage, LLMs interact with CodeScope using a progressive **cheap $\rightarrow$ expensive** workflow:

```mermaid
sequenceDiagram
    autonumber
    actor LLM as LLM Agent
    participant MCP as CodeScope MCP
    participant Core as Core Engine
    participant FS as Local Filesystem

    Note over LLM,FS: Phase 1: Exploration
    LLM->>MCP: list_directory_tree(project_path, max_depth=2)
    MCP->>Core: Apply .gitignore & fallback filters
    Core->>FS: Scan directory structure
    FS-->>MCP: Directory items
    MCP-->>LLM: Filtered tree with token estimates

    Note over LLM,FS: Phase 2: Targeted Search
    LLM->>MCP: search_files(query="def authenticate", search_type="content")
    MCP->>Core: Grep matching files (skipping ignored)
    Core->>FS: Scan files
    FS-->>MCP: Matches with line numbers & snippets
    MCP-->>LLM: Paginated search results

    Note over LLM,FS: Phase 3: Metadata / Inspection
    LLM->>MCP: get_file_metadata(file_path="services/auth.py")
    MCP->>Core: Inspect size, language & tokens
    MCP-->>LLM: { size: 1420 bytes, tokens: ~350, is_binary: false }

    Note over LLM,FS: Phase 4: Targeted / Paginated Read
    LLM->>MCP: read_file(file_path="services/auth.py", offset=0, limit=100)
    MCP->>Core: Validate path security & binary status
    Core->>FS: Read requested line slice
    FS-->>MCP: Content slice
    MCP-->>LLM: Formatted file content with line numbers
```

---

## 📁 Project Structure

```
CodeScope MCP/
├── main.py                     # Server entrypoint (loads .env and starts FastMCP)
├── server.py                   # FastMCP instance & tool registrations
├── config.py                   # Configuration settings, defaults & ignore patterns
├── requirements.txt            # Python dependencies
├── .env.example                # Template for environment variables
│
├── core/                       # Core security, classification & parsing logic
│   ├── path_security.py        # Path resolution, root containment & symlink policy
│   ├── ignore_manager.py       # .gitignore parsing (pathspec) & fallback ignores
│   ├── file_classifier.py      # Binary vs text detection & language mapping
│   └── token_estimator.py      # Token & character count estimation helper
│
├── services/                   # Business logic for MCP operations
│   ├── tree_service.py         # Builds filtered directory hierarchy
│   ├── search_service.py       # Regex & string search (content & filename)
│   ├── read_service.py         # Single & batch file reading with pagination
│   └── metadata_service.py     # File statistics & token inspection
│
├── tools/                      # MCP Tool wrapper endpoints
│   ├── list_directory_tool.py  # list_directory_tree tool
│   ├── search_files_tool.py    # search_files tool
│   ├── file_metadata_tool.py   # get_file_metadata tool
│   ├── read_file_tool.py       # read_file tool
│   └── read_multiple_files_tool.py # read_multiple_files batch tool
│
├── models/                     # Pydantic data schemas & contracts
│   └── schemas.py              # Input / output request & response models
│
├── utils/                      # Utilities & logging
│   └── logger.py               # Configured standard logger
│
└── tests/                      # Pytest unit & integration test suite
    ├── test_path_security.py
    ├── test_ignore_manager.py
    ├── test_tree_service.py
    ├── test_search_service.py
    └── test_read_service.py
```

---

## ⚡ Getting Started

### Prerequisites

- **Python 3.10+** installed
- **Git** installed

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Manthan29-code/CodeScope-MCP.git
   cd "CodeScope MCP"
   ```

2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Environment Configuration

Create a `.env` file from the example template:

```bash
cp .env.example .env
```

Edit `.env` to configure your server and write permissions:

```dotenv
# Server Settings
HOST=127.0.0.1
PORT=8000
DEFAULT_PROJECT_PATH=.         # Fallback workspace root on server
MAX_FILE_SIZE_BYTES=10485760   # 10 MB limit
MAX_LINES_PER_READ=1000        # Max lines returned per read call
ALLOW_SYMLINKS=false           # Prevent symlink escapes

# Access Control & Allowed Roots (SEC-002)
ALLOWED_PROJECT_ROOTS=C:\MyProject   # Central allowlist for both read & write operations
READ_ALLOWED_ROOTS=C:\MyProject      # Semicolon-separated allowlist of readable folders (optional override)

# Write Operations Settings (Opt-in)
ENABLE_WRITE_TOOLS=true
WRITE_ALLOWED_ROOTS=C:\MyProject     # Semicolon-separated allowlist of writable folders
MAX_WRITE_SIZE_BYTES=1000000         # 1 MB write limit per file
MAX_EDITS_PER_CALL=50
MAX_DIFF_CHARS=50000
BLOCK_WRITES_TO_IGNORED=true
MAX_FILES_PER_REPLACE=100
REGEX_TIMEOUT_SECONDS=2.0
MAX_REGEX_PATTERN_LENGTH=500
```

> [!IMPORTANT]
> **`READ_ALLOWED_ROOTS` & `WRITE_ALLOWED_ROOTS` Security Gates**:
> Both read tools (`read_file`, `search_files`, `list_directory_tree`, `get_file_metadata`, `read_multiple_files`) and write tools operate in a strict **fail-closed** mode. If `READ_ALLOWED_ROOTS` (or `ALLOWED_PROJECT_ROOTS`) is empty or if `project_path` is not inside an allowlisted folder, read operations are refused with an access denied error. Similarly, `WRITE_ALLOWED_ROOTS` guards all write tools. Setting `ALLOWED_PROJECT_ROOTS=C:\MyProject` enables safe access to any workspace inside `C:\MyProject\` while blocking unauthorized host directory access.

> [!TIP]
> 📖 **Comprehensive Configuration & Project Sizing Guide**:  
> For an in-depth breakdown of every setting, security implications, and specific configurations for **Small Projects (<100 files)**, **Medium Full-Stack Apps (100–1,500 files)**, and **Large Monorepos (1,500+ files)**, see the dedicated [**CONFIGURATION_GUIDE.md**](CONFIGURATION_GUIDE.md).

#### Quick Project Sizing Reference

| Setting | Small Project (<100 files) | Medium Project (Default) | Large Monorepo (1,500+ files) |
| :--- | :--- | :--- | :--- |
| `MAX_FILE_SIZE_BYTES` | `2097152` (2 MB) | `5242880` (5 MB) | `10485760` (10 MB) |
| `MAX_LINES_PER_READ` | `500` lines | `1000` lines | `2000` – `3000` lines |
| `MAX_WRITE_SIZE_BYTES` | `500000` (500 KB) | `1000000` (1 MB) | `3000000` – `5000000` (3–5 MB) |
| `MAX_EDITS_PER_CALL` | `20` edits | `50` edits | `100` edits |
| `MAX_DIFF_CHARS` | `20000` chars | `50000` chars | `100000` chars |
| `MAX_FILES_PER_REPLACE` | `25` files | `100` files | `300` files |
| `REGEX_TIMEOUT_SECONDS` | `1.0` s | `2.0` s | `3.0` – `4.0` s |
| `MAX_REGEX_PATTERN_LENGTH` | `300` chars | `500` chars | `1000` chars |

---

### Running the Server

Start the local server:

```bash
python main.py
```

By default, the server runs on `http://127.0.0.1:8000` with the MCP endpoint accessible at:
```text
http://127.0.0.1:8000/mcp
```

### 🌐 Connecting to Cloud Chat LLMs (Claude, ChatGPT, Gemini)

To connect remote cloud chat applications to CodeScope running on your local machine, expose port 8000 using an ngrok tunnel:

```bash
ngrok http 8000
```

Copy your public forwarding HTTPS address and append `/mcp` (e.g. `https://<subdomain>.ngrok-free.app/mcp`).

> [!TIP]
> 📖 **Step-by-step connection walkthroughs**:
> For complete setup steps, screenshots, and configuration for **Claude.ai**, **ChatGPT**, and **Google Gemini**, see [**REMOTE_CONNECTORS_GUIDE.md**](REMOTE_CONNECTORS_GUIDE.md).

> [!TIP]
> 🩺 **Troubleshooting "Error in message stream"**:
> If your cloud chat client encounters streaming interruptions during large multi-file edits or heavy file reads, see the dedicated diagnostic and prevention guide: [**TROUBLESHOOTING_MESSAGE_STREAM.md**](TROUBLESHOOTING_MESSAGE_STREAM.md).

> [!WARNING]
> ### 🔄 Important: Refreshing Cached Tool Schemas in Claude.ai & ChatGPT
> If you update server code or toggle Git/Verification tools in `.env`, be aware of how different chat clients cache MCP schemas:
> - **Google Gemini**: Automatically re-queries the `/mcp` endpoint dynamically on new sessions.
> - **Claude.ai & ChatGPT**: Save a static snapshot of discovered tools **inside your Account Connector settings** when you first add the connector. Simply clicking *"New Chat"* will not refresh the tool list.
> - **If an AI reports that a tool is missing or unavailable**:
>   1. **Restart `python main.py`** in your local terminal so the server loads the latest code.
>   2. In **Claude.ai** (Settings → Connectors) or **ChatGPT** (Settings → Apps), click **Sync / Refresh** (or remove and re-add the connector).
>   3. Start a **New Chat** so the chat session picks up the refreshed tool list.

---

## ✍️ Working with Write Tools & AI Prompting

When prompting AI coding assistants (like Cursor, Claude Desktop, or custom agents) connected to CodeScope MCP to generate or modify code, follow these best practices:

### 1. Relative Paths vs. Project Roots
- **`project_path`**: The absolute root of your project (e.g. `C:\MyProject\WorkPulse`).
- **`file_path`**: The clean relative path from `project_path` (e.g. `index.html`, `css/variables.css`, `js/modules/app.js`).
- ❌ Do **not** repeat the project name in the file path (e.g. avoid `WorkPulse/index.html` when `project_path` is already `C:\MyProject\WorkPulse`).

### 2. Automatic Nested Folder Creation (`create_parents=True`)
When writing into nested directories (such as `css/`, `js/modules/`, `assets/icons/`), CodeScope will automatically create all missing parent directories when `create_parents=True` is used.

### 3. File Updates & Rewrites (`overwrite=True`)
To replace an existing file completely, `overwrite=True` is required to prevent accidental overwrites. For partial modifications, AI models can use `edit_file` with exact-match string replacements.

---

### 💡 Example Prompt for AI Assistants (Building Modular Websites)

You can give your AI assistant a prompt like this to build projects end-to-end:

```markdown
Build a complete, modular web application for WorkPulse in `C:\MyProject\WorkPulse` using CodeScope write tools:

- Use `project_path="C:\\MyProject\\WorkPulse"`.
- Create a modular folder structure:
  ├── index.html
  ├── css/
  │   ├── variables.css
  │   ├── base.css
  │   └── components.css
  ├── js/
  │   ├── app.js
  │   └── modules/
  │       ├── state.js
  │       └── utils.js
  └── README.md
- Use `write_file` with `create_parents=True` for each file.
```

---

## 🧪 Automated Verification & `.codescope.toml` Guide

CodeScope MCP includes a sandboxed verification engine (`ENABLE_VERIFICATION_TOOLS=true`) that lets cloud AI assistants run build, lint, and test checks against your local code. This section explains the `.codescope.toml` configuration, why it exists, how to write it, and how to have an LLM generate it for any project.

### 1. What Is `.codescope.toml`?

`.codescope.toml` (templated by [`.codescope.toml.example`](.codescope.toml.example)) is a project-level configuration file placed in your repository root. It defines a whitelist of named verification tasks (e.g. `lint`, `test`, `build`, `typecheck`).

Once defined:
- The AI can discover available checks via `list_checks`.
- The AI can run individual checks via `run_check(name="test")` or everything via `run_all_checks()`.
- Write operations (`write_file`, `edit_file`) can automatically execute checks post-write using `verify=["lint", "test"]`.

---

### 2. Why We Use It (The Security & Control Model)

Allowing remote cloud LLMs to execute arbitrary shell commands is an extreme security risk:
- ❌ **No Arbitrary Remote Code Execution (RCE)**: An LLM could hallucinate destructive commands (`rm -rf /`), leak credentials via `curl`, or download untrusted binaries if given an open terminal. CodeScope MCP **strictly bans arbitrary shell commands**.
- 🔒 **Immutable by the AI (`ProtectedPathError`)**: `.codescope.toml` is a **protected path** in CodeScope's security engine (`core/safety.py`). If an AI agent attempts to modify or delete `.codescope.toml` using `write_file` or `edit_file`, CodeScope instantly aborts with a permission error. This prevents prompt injections from altering your check definitions.
- 🐍 **Smart Python Virtualenv Binding (`{python}`)**: In Python projects, invoking `python` often accidentally targets a global system interpreter missing your dependencies. The `{python}` placeholder automatically detects and resolves to the project's virtualenv interpreter (`.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on Linux/macOS).
- ⚡ **Live Hot-Reloading**: Changes you make to `.codescope.toml` are re-read dynamically on every verification request—no need to restart the CodeScope server.
- 🔄 **Safe Fallback Autodetection**: If `.codescope.toml` does not exist, CodeScope falls back to discovering standard commands from `package.json`, `pyproject.toml`, `Cargo.toml`, or `go.mod`. However, `.codescope.toml` is strongly recommended for custom flags, subdirectories (`cwd`), or monorepos.

---

### 3. How to Make `.codescope.toml`

Place a file named `.codescope.toml` in your project root. Here is the structure:

```toml
# {python} = expands to project virtualenv (.venv/venv/env), else system python
# "cmd" = MUST ALWAYS be a list of strings (raw shell strings are rejected)

[checks.lint]
description = "Ruff linting"
cmd = ["{python}", "-m", "ruff", "check", "."]
timeout = 120

[checks.test]
description = "Run pytest suite"
cmd = ["{python}", "-m", "pytest", "-q"]
timeout = 300

[checks.build]
description = "Production frontend build"
cmd = ["npm", "run", "build"]
cwd = "frontend"
timeout = 600
```

#### Configuration Schema & Rules:
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `[checks.<name>]` | Table | **Yes** | Check name matching `^[A-Za-z0-9_-]{1,40}$` (e.g. `lint`, `test`, `build-ui`). |
| `cmd` | List of Strings | **Yes** | The executable and arguments as separate strings (e.g. `["npm", "test"]`). **Strings like `"npm test"` are rejected** to prevent shell injection. |
| `description` | String | No | Human and AI-readable explanation surfaced in `list_checks`. |
| `timeout` | Integer | No | Execution timeout in seconds (defaults to `VERIFY_DEFAULT_TIMEOUT_SECONDS=300`). |
| `cwd` | String | No | Working directory relative to project root (e.g. `"frontend"` or `"apps/api"`). |

#### Framework & Language Examples:

##### Python (FastAPI / Flask / Django / Package)
```toml
[checks.lint]
description = "Ruff code style and lint check"
cmd = ["{python}", "-m", "ruff", "check", "."]
timeout = 60

[checks.typecheck]
description = "Mypy static type checking"
cmd = ["{python}", "-m", "mypy", "."]
timeout = 120

[checks.test]
description = "Pytest unit tests"
cmd = ["{python}", "-m", "pytest", "-q"]
timeout = 300
```

##### Node.js / TypeScript / React / Next.js
```toml
[checks.lint]
description = "ESLint check"
cmd = ["npm", "run", "lint"]
timeout = 120

[checks.typecheck]
description = "TypeScript compile check"
cmd = ["npx", "tsc", "--noEmit"]
timeout = 120

[checks.test]
description = "Vitest / Jest test suite"
cmd = ["npm", "test", "--", "--run"]
timeout = 300

[checks.build]
description = "Production build verification"
cmd = ["npm", "run", "build"]
timeout = 300
```

##### Rust
```toml
[checks.lint]
description = "Clippy linter"
cmd = ["cargo", "clippy", "--", "-D", "warnings"]
timeout = 180

[checks.test]
description = "Cargo test"
cmd = ["cargo", "test"]
timeout = 300
```

##### Go
```toml
[checks.lint]
description = "Go vet"
cmd = ["go", "vet", "./..."]
timeout = 120

[checks.test]
description = "Go test with race detector"
cmd = ["go", "test", "-race", "./..."]
timeout = 300
```

##### Full-Stack Monorepo
```toml
[checks.backend-lint]
description = "Python backend lint"
cmd = ["{python}", "-m", "ruff", "check", "."]
cwd = "backend"
timeout = 60

[checks.backend-test]
description = "Python backend test"
cmd = ["{python}", "-m", "pytest", "-q"]
cwd = "backend"
timeout = 300

[checks.frontend-lint]
description = "Next.js frontend lint"
cmd = ["npm", "run", "lint"]
cwd = "frontend"
timeout = 120

[checks.frontend-build]
description = "Next.js frontend build"
cmd = ["npm", "run", "build"]
cwd = "frontend"
timeout = 300
```

---

### 4. How to Generate `.codescope.toml` with an LLM by Prompt

> [!IMPORTANT]
> **Can the LLM create `.codescope.toml` directly using `write_file`?**
> **No.** By design, `.codescope.toml` is a protected path. If Claude or ChatGPT calls `write_file(file_path=".codescope.toml", ...)`, CodeScope returns:
> `Access denied: path '.codescope.toml' is protected by safety rules.`
>
> **How to do it instead**:
> - **Option 1 (Recommended - Chat Generation)**: Instruct the LLM to inspect your repo and output the formatted TOML in chat so you can save it.
> - **Option 2 (Draft Template File)**: Instruct the LLM to write to `.codescope.toml.example` (which is permitted), then copy/rename it to `.codescope.toml`.

#### Ready-to-Use Prompts for Claude, ChatGPT & Gemini

##### 📋 Prompt: Automatic Project Discovery & Generation (Option 1 - Output to Chat)
Copy and paste this prompt directly into your cloud chat LLM (Claude.ai, ChatGPT, or Gemini):

```text
Please inspect this repository using CodeScope MCP read tools to create a `.codescope.toml` verification configuration for my project.

Follow these steps:
1. Use `list_directory_tree` (with max_depth=2) to inspect the project layout.
2. Read configuration files like `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, or test configs using `read_file`.
3. Detect the package managers, test runners, linters, and build commands used in this repository.
4. Output a complete, valid `.codescope.toml` block in your chat response according to these rules:
   - Every check must be under `[checks.<name>]` where name matches ^[A-Za-z0-9_-]{1,40}$.
   - The `cmd` parameter MUST be a JSON/TOML array of individual string arguments (e.g. ["npm", "run", "lint"]). NEVER output a single shell string like "npm run lint".
   - For Python projects, use the "{python}" macro for the python executable (e.g. ["{python}", "-m", "pytest"]).
   - Include appropriate `timeout` (in seconds), `description`, and `cwd` (if commands run in a subdirectory).
5. Explain how I should save this file to the root of my project as `.codescope.toml`.
```

##### 📋 Prompt: Monorepo / Multi-Folder Discovery
For repositories with separate client and server subdirectories:

```text
Please inspect both frontend and backend subdirectories in this project using CodeScope MCP read tools.
Identify the lint, test, typecheck, and build commands for each component.
Generate a unified `.codescope.toml` using appropriate `cwd` values (e.g., cwd = "frontend" and cwd = "backend"), ensuring all `cmd` values are formatted as arrays of strings.
```

##### 📋 Prompt: Write to Template File (Option 2 - Auto-Draft)
```text
Inspect the repository dependencies and test scripts using CodeScope read tools.
Then, write a complete verification check configuration into `.codescope.toml.example` using `write_file(file_path=".codescope.toml.example", overwrite=True)`.
Ensure all `cmd` fields are string arrays (e.g. ["npm", "test"]). I will review it and activate it as `.codescope.toml`.
```

---

## 🌐 Exposing with ngrok (Remote / Cloud Setup)

If you are running CodeScope MCP locally and want to connect it to an external AI platform, cloud chat tool, or remote LLM service, you can expose the local Streamable HTTP server securely using **ngrok**.

### Step 1: Install ngrok

Choose the installation method for your operating system:

- **Windows (Winget / Chocolatey):**
  ```powershell
  winget install ngrok.ngrok
  # or
  choco install ngrok
  ```
- **macOS (Homebrew):**
  ```bash
  brew install ngrok/ngrok/ngrok
  ```
- **Linux (Snap / apt):**
  ```bash
  snap install ngrok
  ```
- **Direct Download:** Download the standalone binary from [ngrok.com/download](https://ngrok.com/download).

### Step 2: Authenticate ngrok

1. Sign up for a free account at [dashboard.ngrok.com](https://dashboard.ngrok.com).
2. Copy your authtoken and configure it in your terminal:
   ```bash
   ngrok config add-authtoken <YOUR_NGROK_AUTHTOKEN>
   ```

### Step 3: Start CodeScope MCP Server

Make sure your CodeScope MCP server is running in a terminal:
```bash
python main.py
```
*(Server listens locally on `http://127.0.0.1:8000`)*

### Step 4: Launch ngrok Tunnel

In a separate terminal, start an HTTP tunnel forwarding port `8000`:
```bash
ngrok http 8000
```

ngrok will display a forwarding URL in the dashboard:
```text
Session Status                online
Account                       Your Name (Plan: Free)
Forwarding                    https://a1b2-c3d4.ngrok-free.app -> http://localhost:8000
```

### Step 5: Copy Your Public MCP Endpoint

Your public MCP URL is the forwarding address with the `/mcp` route appended:
```
https://<your-ngrok-subdomain>.ngrok-free.app/mcp
```
*(For example: `https://a1b2-c3d4.ngrok-free.app/mcp`)*

> [!WARNING]
> Always append `/mcp` to your URL in the MCP client settings (e.g. `https://xxxx.ngrok-free.app/mcp`). Accessing the root path `/` will return `404 Not Found`.

## 🔌 Connecting to MCP Clients

### 🌐 Connecting to Cloud Chat LLMs (Claude, ChatGPT & Gemini)

CodeScope MCP is optimized for cloud-based Chat LLMs. Once your ngrok tunnel is live and you have your endpoint (`https://<your-subdomain>.ngrok-free.app/mcp`), you can connect directly:

> [!IMPORTANT]
> **Authentication: Always select "No authentication" (or "None")!**
> CodeScope MCP does not use token authentication; host security is enforced via your private ngrok tunnel and server-side folder allowlists (`READ_ALLOWED_ROOTS` & `WRITE_ALLOWED_ROOTS`). Selecting Bearer/OAuth will cause connection failures.

> 📖 **Comprehensive Walkthrough:** For complete step-by-step instructions, official documentation links, screenshots, and troubleshooting, read [**REMOTE_CONNECTORS_GUIDE.md**](REMOTE_CONNECTORS_GUIDE.md).

#### 1. Claude.ai (Anthropic Remote Connectors)
- **Where**: [claude.ai](https://claude.ai/) → **Settings** → **Connectors** → **Add custom connector**.
- **Connector Name**: `CodeScope MCP`
- **Remote MCP server URL**: `https://<your-subdomain>.ngrok-free.app/mcp` *(e.g. `https://a1b2-c3d4.ngrok-free.app/mcp`)*
- **Authentication**: Leave as **None / No authentication**.
- **Tools**: In chat, open **Search and tools**, enable the connector, and select your tools.
- *Requirement*: Available on eligible Anthropic paid plans (Pro, Team, Enterprise).

#### 2. ChatGPT (OpenAI Custom MCP Servers)
- **Where**: [chatgpt.com](https://chatgpt.com/) → **Settings** → **Apps** → **Add custom MCP server**.
- **Name**: `CodeScope MCP`
- **Connection**: `https://<your-subdomain>.ngrok-free.app/mcp`
- **Authentication**: Select **No authentication**.

#### 3. Google Gemini (Gemini Web App)
- **Where**: [gemini.google.com](https://gemini.google.com/) → **Settings (⚙️)** → **Connected Apps** → **Add a custom app / MCP Server**.
- **MCP Server URL**: `https://<your-subdomain>.ngrok-free.app/mcp`
- **Authentication**: Set to **None / No authentication**.
- **Usage**: Authorize the connection, then in chat trigger tools using `@CodeScope` (e.g. `@CodeScope list files in my project`).

---

### 💻 Configuration for Standalone Chat Clients (e.g. Claude Desktop, LibreChat)

> [!NOTE]
> AI IDEs (Antigravity, Cursor, Windsurf) do **NOT** need this configuration since they have native filesystem access. This is intended only for desktop chat applications (e.g., Claude Desktop, LibreChat) that lack local project awareness.

If you are connecting via a client configuration file:

#### Local Setup (Streamable HTTP):
```json
{
  "mcpServers": {
    "codescope": {
      "url": "http://127.0.0.1:8000/mcp",
      "transport": "streamable-http"
    }
  }
}
```

#### Remote Setup (via ngrok):
```json
{
  "mcpServers": {
    "codescope": {
      "url": "https://a1b2-c3d4.ngrok-free.app/mcp",
      "transport": "streamable-http"
    }
  }
}
```

---

## 🌐 Cross-Platform Support (macOS, Linux & Windows)

CodeScope MCP is designed from the ground up to be **100% OS-independent**. It runs natively on **macOS** (both Apple Silicon M-series and Intel), **Linux**, and **Windows**.

### Why It Works Seamlessly Across Operating Systems

1. **Pure Cross-Platform Dependencies**:
   - Built on `FastMCP`, `Pydantic v2`, `pathspec`, `python-dotenv`, and `chardet`—none of which have Windows-specific bindings or platform restrictions.
   - Uses the `regex` module with automatic fallback to standard library `re`.

2. **POSIX & macOS Native Path Handling**:
   - All internal tool paths are normalized to POSIX forward slashes (`/`), ensuring seamless path matching across macOS, Linux, and Windows.
   - Automatically supports POSIX absolute root paths (e.g. `/Users/username/project` or `/var/www`).

3. **Dynamic Path Delimiters in `.env`**:
   - Automatically detects OS path separators via Python's `os.pathsep`:
     - **macOS / Linux**: Use colons `:` (e.g. `ALLOWED_PROJECT_ROOTS=/Users/alice/repo1:/opt/repo2`)
     - **Windows**: Use semicolons `;` (e.g. `ALLOWED_PROJECT_ROOTS=C:\repo1;D:\repo2`)
     - **Universal**: Comma-separated paths (`,`) are supported across all operating systems.

4. **POSIX Permission Preservation**:
   - When writing or editing files, `atomic_write_bytes()` uses `shutil.copymode()` to preserve POSIX file permissions (e.g. `chmod 0o755` executable scripts).
   - Atomic replacement relies on the POSIX `rename(2)` syscall (`os.replace`) for safe file operations.

5. **macOS Junk File Filtering**:
   - Built-in ignore rules automatically filter `.DS_Store` (macOS Finder metadata) alongside `.git`, `node_modules`, and `Thumbs.db`.

6. **APFS / Case-Preserving Filesystem Support**:
   - Safe case-only file renaming (e.g. `Button.jsx` to `button.jsx`) is verified via inode checks (`samefile()`), preventing collisions on macOS APFS and Windows NTFS.

#### Example macOS / Linux `.env` Configuration:

```dotenv
HOST=127.0.0.1
PORT=8000
DEFAULT_PROJECT_PATH=.

# Access Control (POSIX paths)
ALLOWED_PROJECT_ROOTS=/Users/yourname/MyProject:/Users/yourname/SharedLib

# Write Operations
ENABLE_WRITE_TOOLS=true
WRITE_ALLOWED_ROOTS=/Users/yourname/MyProject
MAX_WRITE_SIZE_BYTES=1000000
MAX_EDITS_PER_CALL=50
MAX_DIFF_CHARS=50000
BLOCK_WRITES_TO_IGNORED=true
MAX_FILES_PER_REPLACE=100
REGEX_TIMEOUT_SECONDS=2.0
MAX_REGEX_PATTERN_LENGTH=500
```

---

## 🔒 Security & Constraints

- **Fail-Closed Read & Write Allowlists**: File operations are strictly bounded by `READ_ALLOWED_ROOTS` and `WRITE_ALLOWED_ROOTS` (or centralized `ALLOWED_PROJECT_ROOTS`). Read and write requests to unauthorized roots, sibling directories, or raw drive/filesystem roots (`C:\`, `/`) are strictly refused.
- **Protected Path Shield**: Protects `.git/`, `.env`, private keys (`*.pem`, `*.key`, `id_rsa*`) from being read, written, or modified.
- **Strict Path Containment**: Resolves all relative paths against the provided `project_path`. Attempts to escape the directory via `../` or absolute path jumps raise security exceptions.
- **Symlink Refusal**: Rejects symlinks by default (`ALLOW_SYMLINKS=false`) to prevent filesystem traversal via aliased paths.
- **Binary Content Guard**: Detects binary content to avoid corrupting text files or dumping raw bytes into prompts.
- **Style Preservation & Atomic Writes**: Preserves original line endings (CRLF/LF), BOM, and encodings, writing updates via temporary files to avoid partial file corruption.

---

## 🧪 Running Tests

CodeScope includes a full pytest test suite covering path security, ignore managers, tree building, search, reading services, and write/edit/file operations:

```bash
python -m pytest -q
```

---

## 📚 Documentation & Reference Guides

- 📖 [**CONFIGURATION_GUIDE.md**](CONFIGURATION_GUIDE.md): Sizing environment limits and performance profiles for small, medium, and large monorepos.
- 🌐 [**REMOTE_CONNECTORS_GUIDE.md**](REMOTE_CONNECTORS_GUIDE.md): Complete setup walkthrough for connecting Claude.ai, ChatGPT, and Google Gemini over ngrok.
- 🩺 [**TROUBLESHOOTING_MESSAGE_STREAM.md**](TROUBLESHOOTING_MESSAGE_STREAM.md): Identifying causes, prevention strategies, and diagnostic steps for *"Error in message stream"*.
- 🏛️ [**BACKEND_DOCUMENTATION.md**](BACKEND_DOCUMENTATION.md): Deep-dive backend architecture, data contracts, and security enforcement details.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).


