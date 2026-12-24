import os
import re
from pathlib import Path
from typing import List
from dotenv import load_dotenv, dotenv_values

SERVER_DIR: Path = Path(__file__).resolve().parent
ENV_PATH: Path = SERVER_DIR / ".env"

def _dotenv_values(path: Path) -> dict:
    """Parsed non-empty .env values; an empty dict when the file is missing or unreadable."""
    try:
        if not path.is_file():
            return {}
        return {k: v for k, v in dotenv_values(dotenv_path=path).items() if v is not None}
    except OSError:
        return {}

# Process environment as it was before any .env value was applied. Hot reload uses it to
# restore a key that the .env file no longer sets.
_PROCESS_ENV_SNAPSHOT: dict = dict(os.environ)

load_dotenv(dotenv_path=ENV_PATH, override=True)
# Keys that the current .env file sets, and therefore wrote into os.environ.
_env_file_keys: set = set(_dotenv_values(ENV_PATH))
try:
    _last_env_mtime: float = ENV_PATH.stat().st_mtime if ENV_PATH.is_file() else -1.0
except OSError:
    _last_env_mtime = -1.0

# Server Settings
HOST: str = os.getenv("HOST", "127.0.0.1")
PORT: int = int(os.getenv("PORT", "8000"))
DEFAULT_PROJECT_PATH: str = os.getenv("DEFAULT_PROJECT_PATH", str(Path.cwd().resolve()))
PROJECT_ROOT: Path = Path(DEFAULT_PROJECT_PATH).resolve()

def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}

def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default

# Security & Constraints
MAX_FILE_SIZE_BYTES: int = int(os.getenv("MAX_FILE_SIZE_BYTES", str(10 * 1024 * 1024)))  # 10 MB
MAX_LINES_PER_READ: int = int(os.getenv("MAX_LINES_PER_READ", "1000"))
ALLOW_SYMLINKS: bool = os.getenv("ALLOW_SYMLINKS", "false").lower() in ("true", "1", "yes")

# Default Ignore Patterns (fallback for projects without .gitignore or for common junk dirs)
DEFAULT_IGNORE_PATTERNS: List[str] = [
    "node_modules",
    "node_modules/",
    ".venv",
    ".venv/",
    "venv",
    "venv/",
    "env",
    "env/",
    ".git",
    ".git/",
    ".hg",
    ".svn",
    "__pycache__",
    "__pycache__/",
    "*.pyc",
    "*.pyo",
    "*.pyd",
    ".pytest_cache",
    ".mypy_cache",
    ".coverage",
    "dist",
    "dist/",
    "build",
    "build/",
    ".next",
    ".next/",
    ".nuxt",
    ".nuxt/",
    "*.egg-info",
    "*.egg-info/",
    "*.lock",
    "package-lock.json",
    "yarn.lock",
    ".DS_Store",
    "Thumbs.db",
]

# Whitelist of patterns ignored in .gitignore that CodeScope MCP is allowed to access
# (e.g. "*.md,plan/**,spec.md")
_allow_ignored_raw = os.getenv("CODESCOPE_ALLOW_IGNORED", "").strip()
CODESCOPE_ALLOW_IGNORED: List[str] = [
    p.strip() for p in re.split(r"[,;]", _allow_ignored_raw) if p.strip()
] if _allow_ignored_raw else []

def _parse_roots(raw_str: str) -> List[str]:
    if not raw_str:
        return []

    # First split on universal/explicit delimiters ';' and ',' across all platforms
    # so Windows-style ';' configs and comma-separated lists work everywhere.
    parts: List[str] = []
    for chunk in re.split(r"[;,]", raw_str):
        chunk = chunk.strip()
        if not chunk:
            continue
        if os.pathsep == ":" and ":" in chunk:
            # Split on ':' only when it is NOT a Windows drive-letter colon (e.g. C:\foo or C:/foo)
            start = 0
            for idx, ch in enumerate(chunk):
                if ch == ":":
                    is_drive_colon = (
                        (idx == 1 or chunk[idx - 2] == ":")
                        and chunk[idx - 1].isalpha()
                        and (idx + 1 == len(chunk) or chunk[idx + 1] in ("\\", "/"))
                    )
                    if not is_drive_colon:
                        seg = chunk[start:idx].strip()
                        if seg:
                            parts.append(seg)
                        start = idx + 1
            tail = chunk[start:].strip()
            if tail:
                parts.append(tail)
        else:
            parts.append(chunk)

    return parts

def _select_roots(explicit_raw: str, central: List[str]) -> List[str]:
    """
    Root list for READ_ALLOWED_ROOTS or WRITE_ALLOWED_ROOTS. An explicit value that is not blank
    wins. Otherwise the central ALLOWED_PROJECT_ROOTS applies. Startup and hot reload both use this.
    """
    if explicit_raw:
        return _parse_roots(explicit_raw)
    return list(central)


# Project Roots & Access Control (SEC-002)
_central_roots_raw = os.getenv("ALLOWED_PROJECT_ROOTS", "").strip()
ALLOWED_PROJECT_ROOTS: List[str] = _parse_roots(_central_roots_raw)

_read_roots_raw = os.getenv("READ_ALLOWED_ROOTS", "").strip()
READ_ALLOWED_ROOTS: List[str] = _select_roots(_read_roots_raw, ALLOWED_PROJECT_ROOTS)

# Write Operations Settings (Part 3)
ENABLE_WRITE_TOOLS: bool = os.getenv("ENABLE_WRITE_TOOLS", "false").lower() in ("true", "1", "yes")

_allowed_roots_raw = os.getenv("WRITE_ALLOWED_ROOTS", "").strip()
WRITE_ALLOWED_ROOTS: List[str] = _select_roots(_allowed_roots_raw, ALLOWED_PROJECT_ROOTS)

MAX_WRITE_SIZE_BYTES: int = int(os.getenv("MAX_WRITE_SIZE_BYTES", "1000000"))
MAX_EDITS_PER_CALL: int = int(os.getenv("MAX_EDITS_PER_CALL", "50"))
MAX_DIFF_CHARS: int = int(os.getenv("MAX_DIFF_CHARS", "20000"))
BLOCK_WRITES_TO_IGNORED: bool = os.getenv("BLOCK_WRITES_TO_IGNORED", "true").lower() in ("true", "1", "yes")

PROTECTED_PATH_PATTERNS: List[str] = [
    ".git/",
    ".env",
    ".env.*",
    "!.env.example",
    "*.pem",
    "*.key",
    "id_rsa*",
    "id_ed25519*",
    ".codescope.toml",
]

# Replace and Regex Operations Settings (Part 4)
MAX_FILES_PER_REPLACE: int = int(os.getenv("MAX_FILES_PER_REPLACE", "100"))
REGEX_TIMEOUT_SECONDS: float = float(os.getenv("REGEX_TIMEOUT_SECONDS", "2.0"))
MAX_REGEX_PATTERN_LENGTH: int = int(os.getenv("MAX_REGEX_PATTERN_LENGTH", "500"))

# Git Integration Settings
ENABLE_GIT_TOOLS: bool = _env_bool("ENABLE_GIT_TOOLS", False)
GIT_CONFIRM_MODE: str = os.getenv("GIT_CONFIRM_MODE", "auto").strip().lower()
if GIT_CONFIRM_MODE not in {"auto", "elicit", "code", "direct"}:
    GIT_CONFIRM_MODE = "auto"
GIT_CONFIRM_TTL_SECONDS: int = _env_int("GIT_CONFIRM_TTL_SECONDS", 300)
GIT_COMMAND_TIMEOUT_SECONDS: int = _env_int("GIT_COMMAND_TIMEOUT_SECONDS", 30)
GIT_MAX_DIFF_LINES: int = _env_int("GIT_MAX_DIFF_LINES", 2000)

# Automated Verification Settings
ENABLE_VERIFICATION_TOOLS: bool = _env_bool("ENABLE_VERIFICATION_TOOLS", False)
VERIFY_CONFIG_FILENAME: str = os.getenv("VERIFY_CONFIG_FILENAME", ".codescope.toml")
VERIFY_AUTODETECT: bool = _env_bool("VERIFY_AUTODETECT", True)
VERIFY_DEFAULT_TIMEOUT_SECONDS: int = _env_int("VERIFY_DEFAULT_TIMEOUT_SECONDS", 300)
VERIFY_MAX_OUTPUT_CHARS: int = _env_int("VERIFY_MAX_OUTPUT_CHARS", 20000)


def _apply_env_file_values(values: dict) -> None:
    """
    Makes os.environ match the .env file. Keys the file sets are written. A key the file set
    before but no longer sets is revoked: it gets its real process-environment value back, or is
    removed when the process never had one. Without this, a removed setting keeps its old value.
    """
    global _env_file_keys
    for key in _env_file_keys - set(values):
        if key in _PROCESS_ENV_SNAPSHOT:
            os.environ[key] = _PROCESS_ENV_SNAPSHOT[key]
        else:
            os.environ.pop(key, None)
    for key, value in values.items():
        os.environ[key] = value
    _env_file_keys = set(values)


def reload_if_changed() -> bool:
    """
    Checks if .env has been modified on disk. If modified, reloads .env
    and updates all dynamic configuration variables in memory. A key that .env no longer sets
    (or a deleted .env file) is revoked, not left at its old value.
    Returns True if a reload occurred, False otherwise.
    Takes ~5 microseconds when file has not changed.
    """
    global _last_env_mtime, ALLOWED_PROJECT_ROOTS, READ_ALLOWED_ROOTS, WRITE_ALLOWED_ROOTS
    global ENABLE_WRITE_TOOLS, MAX_WRITE_SIZE_BYTES, MAX_EDITS_PER_CALL, MAX_DIFF_CHARS
    global BLOCK_WRITES_TO_IGNORED, CODESCOPE_ALLOW_IGNORED, _allow_ignored_raw
    global MAX_FILES_PER_REPLACE, REGEX_TIMEOUT_SECONDS, MAX_REGEX_PATTERN_LENGTH
    global ENABLE_GIT_TOOLS, GIT_CONFIRM_MODE, GIT_CONFIRM_TTL_SECONDS
    global GIT_COMMAND_TIMEOUT_SECONDS, GIT_MAX_DIFF_LINES
    global ENABLE_VERIFICATION_TOOLS, VERIFY_CONFIG_FILENAME, VERIFY_AUTODETECT
    global VERIFY_DEFAULT_TIMEOUT_SECONDS, VERIFY_MAX_OUTPUT_CHARS

    try:
        env_exists = ENV_PATH.is_file()
        mtime = ENV_PATH.stat().st_mtime if env_exists else -1.0
    except OSError:
        return False

    if not env_exists:
        if not _env_file_keys:
            # Nothing was loaded from a file, so there is nothing to revoke.
            _last_env_mtime = -1.0
            return False
    elif mtime <= _last_env_mtime:
        return False

    vals = _dotenv_values(ENV_PATH)
    _apply_env_file_values(vals)
    _last_env_mtime = mtime

    # Project Roots & Access Control (SEC-002). Read from os.environ after the sync above, with
    # the same precedence as startup, so a blank or removed key behaves the same at both times.
    ALLOWED_PROJECT_ROOTS = _parse_roots(os.getenv("ALLOWED_PROJECT_ROOTS", "").strip())
    READ_ALLOWED_ROOTS = _select_roots(os.getenv("READ_ALLOWED_ROOTS", "").strip(), ALLOWED_PROJECT_ROOTS)

    # Write Operations Settings
    if "ENABLE_WRITE_TOOLS" in vals:
        ENABLE_WRITE_TOOLS = (vals["ENABLE_WRITE_TOOLS"] or "false").lower() in ("true", "1", "yes")
    else:
        ENABLE_WRITE_TOOLS = os.getenv("ENABLE_WRITE_TOOLS", "false").lower() in ("true", "1", "yes")

    WRITE_ALLOWED_ROOTS = _select_roots(os.getenv("WRITE_ALLOWED_ROOTS", "").strip(), ALLOWED_PROJECT_ROOTS)

    _allow_ignored_raw = os.getenv("CODESCOPE_ALLOW_IGNORED", "").strip()
    CODESCOPE_ALLOW_IGNORED = [
        p.strip() for p in re.split(r"[,;]", _allow_ignored_raw) if p.strip()
    ] if _allow_ignored_raw else []

    BLOCK_WRITES_TO_IGNORED = os.getenv("BLOCK_WRITES_TO_IGNORED", "true").lower() in ("true", "1", "yes")
    MAX_WRITE_SIZE_BYTES = int(os.getenv("MAX_WRITE_SIZE_BYTES", "1000000"))
    MAX_EDITS_PER_CALL = int(os.getenv("MAX_EDITS_PER_CALL", "50"))
    MAX_DIFF_CHARS = int(os.getenv("MAX_DIFF_CHARS", "20000"))
    MAX_FILES_PER_REPLACE = int(os.getenv("MAX_FILES_PER_REPLACE", "100"))
    REGEX_TIMEOUT_SECONDS = float(os.getenv("REGEX_TIMEOUT_SECONDS", "2.0"))
    MAX_REGEX_PATTERN_LENGTH = int(os.getenv("MAX_REGEX_PATTERN_LENGTH", "500"))
    MAX_FILE_SIZE_BYTES = int(os.getenv("MAX_FILE_SIZE_BYTES", str(10 * 1024 * 1024)))
    MAX_LINES_PER_READ = int(os.getenv("MAX_LINES_PER_READ", "1000"))
    ALLOW_SYMLINKS = os.getenv("ALLOW_SYMLINKS", "false").lower() in ("true", "1", "yes")

    ENABLE_GIT_TOOLS = _env_bool("ENABLE_GIT_TOOLS", False)
    _git_mode = os.getenv("GIT_CONFIRM_MODE", "auto").strip().lower()
    GIT_CONFIRM_MODE = _git_mode if _git_mode in {"auto", "elicit", "code", "direct"} else "auto"
    GIT_CONFIRM_TTL_SECONDS = _env_int("GIT_CONFIRM_TTL_SECONDS", 300)
    GIT_COMMAND_TIMEOUT_SECONDS = _env_int("GIT_COMMAND_TIMEOUT_SECONDS", 30)
    GIT_MAX_DIFF_LINES = _env_int("GIT_MAX_DIFF_LINES", 2000)

    ENABLE_VERIFICATION_TOOLS = _env_bool("ENABLE_VERIFICATION_TOOLS", False)
    VERIFY_CONFIG_FILENAME = os.getenv("VERIFY_CONFIG_FILENAME", ".codescope.toml")
    VERIFY_AUTODETECT = _env_bool("VERIFY_AUTODETECT", True)
    VERIFY_DEFAULT_TIMEOUT_SECONDS = _env_int("VERIFY_DEFAULT_TIMEOUT_SECONDS", 300)
    VERIFY_MAX_OUTPUT_CHARS = _env_int("VERIFY_MAX_OUTPUT_CHARS", 20000)

    try:
        from core import ignore_manager
        ignore_manager.clear_cache()
    except Exception:
        pass

    try:
        from utils.logger import logger
        logger.info(f"Hot-reloaded .env: READ_ALLOWED_ROOTS={READ_ALLOWED_ROOTS}, WRITE_ALLOWED_ROOTS={WRITE_ALLOWED_ROOTS}")
    except Exception:
        pass

    return True
