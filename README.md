<p align="center">
  <img src="assets/codescope-logo.svg" alt="CodeScope MCP Logo" width="140" />
</p>

# 🔭 CodeScope MCP

> **Intelligent, Token-Optimized Codebase Context MCP Server Built for Cloud Chat LLMs (Claude, ChatGPT, Gemini).**

CodeScope MCP provides cloud-based Chat LLM applications with controlled, intelligent, and context-efficient access to local codebases over the **Model Context Protocol (MCP)** using **Streamable HTTP transport**.

Instead of naively dumping entire folders or overwhelming context windows with garbage files (`node_modules`, `.venv`, binaries, lock files), CodeScope acts as a security and context firewall, offering a layered toolset for codebase exploration, code search, and file retrieval.

---

## 🎬 Demo

▶️ **[Watch Demo Video](assets/X2Twitter.com_6YOPJo5631FILApu_720p.mp4)**

---

## 📑 Table of Contents

- [Demo](#-demo)

- [What This Is About](#-what-this-is-about)
- [Why You Should Use It](#-why-you-should-use-it)
- [What It Does (Core Tools)](#-what-it-does-core-tools)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation & Setup](#installation--setup)
  - [Environment Configuration](#environment-configuration)
  - [Configuration & Sizing Guide](CONFIGURATION_GUIDE.md)
  - [Running the Server](#running-the-server)
- [Architecture Overview](#-architecture-overview)
- [System Flow & Layered Discovery](#-system-flow--layered-discovery)
- [Project Structure](#-project-structure)
- [Target Audience: Built for Cloud Chat LLMs (Not for AI IDEs)](#-target-audience-built-for-cloud-chat-llms-not-for-ai-ides)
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

Raw filesystem access for LLMs often causes **context window blowup** (`node_modules/`, `.git/`, `.venv/`), **high token costs** from reading huge lock files, **binary corruption**, and **path traversal risks**.  
**CodeScope MCP** solves this by acting as a security and context firewall built on **FastMCP** with **Streamable HTTP**.  
It provides `.gitignore`-aware directory trees, fast regex/content search, pre-read token estimates, and paginated file reading.  
Sensitive paths (`.env`, `.git`, private keys) and binary files are blocked automatically before entering the LLM prompt.  
📖 *Full problem breakdown: [FEATURES_AND_TOOLS.md](FEATURES_AND_TOOLS.md#-what-this-is-about)*

---

## 🚀 Why You Should Use It

- **`.gitignore` + Fallback Filtering**: Automatically skips dependency folders, caches, and build outputs instead of dumping thousands of irrelevant files.
- **Line-by-Line Pagination & Batching**: Reads targeted `offset`/`limit` line slices and batches multi-file reads in a single call.
- **Fast Filtered Search & Token Estimates**: Supports regex/glob search with `has_more` pagination and reports pre-read token estimates.
- **Strict Security & Binary Protection**: Enforces fail-closed root allowlists, path containment, and automatic binary refusal over **Streamable HTTP**.
- 📖 *Full comparison table: [FEATURES_AND_TOOLS.md](FEATURES_AND_TOOLS.md#-why-you-should-use-it)*

---

## 🛠️ What It Does (Core Tools)

- **Read Tools (Always Available)**: `list_directory_tree`, `search_files`, `get_file_metadata`, `read_file`, and `read_multiple_files`.
- **Write & Edit Tools (`ENABLE_WRITE_TOOLS=true`)**: `write_file`, `edit_file`, `delete_file`, `move_file`, `copy_file`, and `replace_in_files` with atomic writes and hash checks.
- **Git Integration (`ENABLE_GIT_TOOLS=true`)**: Read-only inspection (`git_status`, `git_diff`, `git_log`, `git_show`, `git_branch_list`), branch switching, and approval-gated `git_commit` / `git_push` / `git_merge`.
- **Automated Verification (`ENABLE_VERIFICATION_TOOLS=true`)**: Run pre-approved lint, test, and build checks from `.codescope.toml` via `list_checks`, `run_check`, and `run_all_checks`.
- 📖 *Detailed tool reference: [FEATURES_AND_TOOLS.md](FEATURES_AND_TOOLS.md#-what-it-does-core-tools)*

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

## 🏗️ Architecture Overview

CodeScope MCP separates transport, MCP tool wrappers, service orchestration, and core security/analysis into four clean layers over Streamable HTTP.  
Requests flow from the cloud LLM through ngrok and FastMCP into `core/` guards (`PathSecurity`, `IgnoreManager`, `FileClassifier`, `TokenEstimator`) before touching disk.  
🏛️ *See the full Mermaid architecture diagram in [ARCHITECTURE.md](ARCHITECTURE.md#-architecture-overview).*

---

## 🔄 System Flow & Layered Discovery

LLMs follow a progressive **cheap → expensive** workflow: filtered directory tree → targeted search → metadata/token inspection → paginated line reads.  
This layered discovery pattern prevents dumping whole files or ignored folders into the context window.  
🔄 *See the full sequence diagram in [ARCHITECTURE.md](ARCHITECTURE.md#-system-flow--layered-discovery).*

---

## 📁 Project Structure

The codebase is organized into `main.py`/`server.py`/`config.py` at the root, with modular `core/`, `services/`, `tools/`, `models/`, `utils/`, and `tests/` packages.  
Each MCP tool in `tools/` delegates business logic to `services/` and security/filtering checks to `core/`.  
📁 *See the full directory tree in [ARCHITECTURE.md](ARCHITECTURE.md#-project-structure).*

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
> `ProtectedPathError: '.codescope.toml' is protected and cannot be modified through CodeScope`.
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

- 🛠️ [**FEATURES_AND_TOOLS.md**](FEATURES_AND_TOOLS.md): Full problem breakdown, feature comparison table, and complete MCP tool reference.
- 🏗️ [**ARCHITECTURE.md**](ARCHITECTURE.md): System architecture Mermaid diagram, layered discovery sequence flow, and full directory tree.
- 📖 [**CONFIGURATION_GUIDE.md**](CONFIGURATION_GUIDE.md): Sizing environment limits and performance profiles for small, medium, and large monorepos.
- 🌐 [**REMOTE_CONNECTORS_GUIDE.md**](REMOTE_CONNECTORS_GUIDE.md): Complete setup walkthrough for connecting Claude.ai, ChatGPT, and Google Gemini over ngrok.
- 🩺 [**TROUBLESHOOTING_MESSAGE_STREAM.md**](TROUBLESHOOTING_MESSAGE_STREAM.md): Identifying causes, prevention strategies, and diagnostic steps for *"Error in message stream"*.
- 🏛️ [**BACKEND_DOCUMENTATION.md**](BACKEND_DOCUMENTATION.md): Deep-dive backend architecture, data contracts, and security enforcement details.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).


