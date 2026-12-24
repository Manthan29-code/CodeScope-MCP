"""Regression tests for config defaults and hot reload consistency (C16, C18, C36)."""
import os

import pytest

import config
from core.path_security import ReadRootNotAllowedError, verify_read_root
from core.write_guard import RootNotAllowedError, begin_write
from services.write_service import write_one

# Keys that the reload tests may write into os.environ. Each one is set and then deleted through
# monkeypatch so that pytest records the original state and restores it after the test.
_RELOAD_ENV_KEYS = (
    "ENABLE_WRITE_TOOLS",
    "ALLOWED_PROJECT_ROOTS",
    "READ_ALLOWED_ROOTS",
    "WRITE_ALLOWED_ROOTS",
    "HOST",
)

_RELOAD_CONFIG_ATTRS = (
    "ENABLE_WRITE_TOOLS",
    "ALLOWED_PROJECT_ROOTS",
    "READ_ALLOWED_ROOTS",
    "WRITE_ALLOWED_ROOTS",
)


def _write_env(path, text, ts):
    """Write a .env file and give it an explicit mtime so each reload sees a change."""
    path.write_text(text, encoding="utf-8")
    os.utime(path, (ts, ts))


@pytest.fixture
def reload_sandbox(tmp_path, monkeypatch):
    """Point hot reload at a temporary .env file and restore every reloaded setting afterwards."""
    env_file = tmp_path / "server.env"
    monkeypatch.setattr(config, "ENV_PATH", env_file)
    monkeypatch.setattr(config, "_last_env_mtime", -1.0)
    monkeypatch.setattr(config, "_env_file_keys", set())
    for key in _RELOAD_ENV_KEYS:
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)
    for attr in _RELOAD_CONFIG_ATTRS:
        monkeypatch.setattr(config, attr, getattr(config, attr))
    return env_file


@pytest.fixture
def two_repos(tmp_path, monkeypatch):
    """
    Two project folders. The server's working directory is repo_a, and DEFAULT_PROJECT_PATH is repo_b.
    Both sit under the allowed roots, so only the choice of root differs.
    """
    repo_a = tmp_path / "repo_a"
    repo_b = tmp_path / "repo_b"
    repo_a.mkdir()
    repo_b.mkdir()
    monkeypatch.setattr(config, "ENV_PATH", tmp_path / "absent.env")
    monkeypatch.setattr(config, "_last_env_mtime", -1.0)
    monkeypatch.setattr(config, "_env_file_keys", set())
    monkeypatch.setattr(config, "ENABLE_WRITE_TOOLS", True)
    monkeypatch.setattr(config, "READ_ALLOWED_ROOTS", [str(tmp_path)])
    monkeypatch.setattr(config, "WRITE_ALLOWED_ROOTS", [str(tmp_path)])
    monkeypatch.setattr(config, "DEFAULT_PROJECT_PATH", str(repo_b))
    monkeypatch.chdir(repo_a)
    return repo_a, repo_b


# ---------------------------------------------------------------- C16: '.' means DEFAULT_PROJECT_PATH

@pytest.mark.parametrize("project_path", [".", "./", ""])
def test_default_project_path_used_for_dot_and_empty_in_write_and_read(two_repos, project_path):
    _, repo_b = two_repos
    assert begin_write(project_path) == repo_b.resolve()
    assert verify_read_root(project_path) == repo_b.resolve()


def test_write_with_dot_project_path_lands_in_default_project_not_cwd(two_repos):
    repo_a, repo_b = two_repos
    write_one(".", "notes.txt", "hello\n")
    assert (repo_b / "notes.txt").read_text(encoding="utf-8") == "hello\n"
    assert not (repo_a / "notes.txt").exists()


def test_default_project_path_outside_allowed_roots_is_still_refused(two_repos, tmp_path, monkeypatch):
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    monkeypatch.setattr(config, "WRITE_ALLOWED_ROOTS", [str(allowed)])
    monkeypatch.setattr(config, "READ_ALLOWED_ROOTS", [str(allowed)])
    with pytest.raises(RootNotAllowedError):
        begin_write(".")
    with pytest.raises(ReadRootNotAllowedError):
        verify_read_root(".")


# ---------------------------------------------------------------- C18: hot reload revokes removed keys

def test_reload_revokes_key_removed_from_env_file(reload_sandbox, tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    _write_env(reload_sandbox, f"ENABLE_WRITE_TOOLS=true\nALLOWED_PROJECT_ROOTS={root}\n", 1_000_000_000)
    assert config.reload_if_changed() is True
    assert config.ENABLE_WRITE_TOOLS is True
    assert config.READ_ALLOWED_ROOTS == [str(root)]

    _write_env(reload_sandbox, "HOST=127.0.0.1\n", 1_000_000_100)
    assert config.reload_if_changed() is True
    assert config.ENABLE_WRITE_TOOLS is False
    assert "ENABLE_WRITE_TOOLS" not in os.environ
    assert config.ALLOWED_PROJECT_ROOTS == []
    assert config.READ_ALLOWED_ROOTS == []
    assert config.WRITE_ALLOWED_ROOTS == []


def test_reload_restores_process_value_when_env_file_stops_setting_it(reload_sandbox, monkeypatch):
    monkeypatch.setitem(config._PROCESS_ENV_SNAPSHOT, "ENABLE_WRITE_TOOLS", "true")
    _write_env(reload_sandbox, "ENABLE_WRITE_TOOLS=false\n", 1_000_000_000)
    config.reload_if_changed()
    assert config.ENABLE_WRITE_TOOLS is False
    assert os.environ["ENABLE_WRITE_TOOLS"] == "false"

    _write_env(reload_sandbox, "HOST=127.0.0.1\n", 1_000_000_100)
    config.reload_if_changed()
    assert os.environ["ENABLE_WRITE_TOOLS"] == "true"
    assert config.ENABLE_WRITE_TOOLS is True


def test_reload_revokes_everything_when_env_file_is_deleted(reload_sandbox):
    _write_env(reload_sandbox, "ENABLE_WRITE_TOOLS=true\n", 1_000_000_000)
    assert config.reload_if_changed() is True
    assert config.ENABLE_WRITE_TOOLS is True

    reload_sandbox.unlink()
    assert config.reload_if_changed() is True
    assert config.ENABLE_WRITE_TOOLS is False
    assert "ENABLE_WRITE_TOOLS" not in os.environ


# ---------------------------------------------------------------- C36: blank roots fall back on reload too

def test_blank_roots_on_reload_fall_back_to_allowed_project_roots(reload_sandbox, tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    _write_env(
        reload_sandbox,
        f"ALLOWED_PROJECT_ROOTS={root}\nREAD_ALLOWED_ROOTS=\nWRITE_ALLOWED_ROOTS=\n",
        1_000_000_000,
    )
    assert config.reload_if_changed() is True
    assert config.READ_ALLOWED_ROOTS == [str(root)]
    assert config.WRITE_ALLOWED_ROOTS == [str(root)]
