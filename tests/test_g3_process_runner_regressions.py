import asyncio
import os
import signal
import sys
import time

import pytest
from utils.process_runner import (
    IS_WINDOWS,
    ExecutableNotFound,
    _OutputCapture,
    run_command,
)

posix_only = pytest.mark.skipif(IS_WINDOWS, reason="uses POSIX process groups and executable bits")

# Parent process that starts a grandchild, records its pid, then sleeps.
# argv[2] == "detach" starts the grandchild in its own session, so it leaves the process group.
# The grandchild inherits the parent's stdout and stderr, so it holds the pipes open.
GRANDCHILD_PARENT = (
    "import subprocess, sys, time\n"
    "kwargs = {'start_new_session': True} if sys.argv[2] == 'detach' else {}\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'], **kwargs)\n"
    "open(sys.argv[1], 'w').write(str(child.pid))\n"
    "time.sleep(600)\n"
)


def _alive(pid: int) -> bool:
    """True while the process exists and is not a zombie (Linux /proc)."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as fh:
            state = fh.read().rsplit(")", 1)[1].split()[0]
    except FileNotFoundError:
        return False
    return state != "Z"


def _wait_gone(pid: int, seconds: float = 5.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not _alive(pid):
            return True
        time.sleep(0.05)
    return not _alive(pid)


def _kill_quietly(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


# ---------------------------------------------------------------- C14: capped reading

def test_capture_keeps_short_output_whole():
    cap = _OutputCapture(100)
    cap.feed(b"hello ")
    cap.feed(b"world")
    assert cap.render() == ("hello world", False)


def test_capture_bounds_memory_and_keeps_head_and_tail():
    cap = _OutputCapture(100)
    for _ in range(1000):
        cap.feed(b"a" * 1000)
    cap.feed(b"END")
    text, cut = cap.render()
    assert cut is True
    assert text.startswith("a" * 50)
    assert text.endswith("END")
    assert "characters omitted" in text
    assert len(cap._head) + len(cap._tail) <= 100


def test_large_output_is_not_held_in_full(tmp_path):
    # The child writes 50 MB. The result must stay near the cap, and the output is
    # reported as truncated.
    res = _run(
        [sys.executable, "-c", "import sys; sys.stdout.write('x' * 52428800)"],
        cwd=tmp_path, max_output_chars=1000,
    )
    assert res.ok is True
    assert res.truncated is True
    assert len(res.stdout) <= 1000 + 100
    assert "characters omitted" in res.stdout


def test_stderr_is_capped_too(tmp_path):
    res = _run(
        [sys.executable, "-c", "import sys; sys.stderr.write('e' * 20000)"],
        cwd=tmp_path, max_output_chars=500,
    )
    assert res.truncated is True
    assert len(res.stderr) <= 500 + 100


# ---------------------------------------------------------------- C30: timeout and pipes

@posix_only
def test_timeout_returns_when_grandchild_holds_pipes(tmp_path):
    # The grandchild stays in the process group, so the group kill reaches it.
    if not os.path.isdir("/proc"):
        pytest.skip("liveness check needs Linux /proc")
    pidfile = tmp_path / "grandchild.pid"
    start = time.monotonic()
    try:
        res = _run(
            [sys.executable, "-c", GRANDCHILD_PARENT, str(pidfile), "same"],
            cwd=tmp_path, timeout=2,
        )
        assert res.timed_out is True
        assert time.monotonic() - start < 20
        grandchild = int(pidfile.read_text())
        assert _wait_gone(grandchild), "grandchild in the process group survived the timeout kill"
    finally:
        if pidfile.exists():
            _kill_quietly(int(pidfile.read_text()))


@posix_only
def test_timeout_does_not_hang_on_pipe_held_outside_group(tmp_path):
    # Limit of the stdlib approach: a grandchild that starts its own session leaves the group,
    # so the group kill cannot reach it. The run must still return within a bound and must
    # not wait for the pipes to close.
    pidfile = tmp_path / "grandchild.pid"
    start = time.monotonic()
    try:
        res = _run(
            [sys.executable, "-c", GRANDCHILD_PARENT, str(pidfile), "detach"],
            cwd=tmp_path, timeout=2,
        )
        assert res.timed_out is True
        assert time.monotonic() - start < 20
    finally:
        if pidfile.exists():
            _kill_quietly(int(pidfile.read_text()))


# ---------------------------------------------------------------- C46: relative executable

@posix_only
def test_relative_executable_resolves_against_check_cwd(tmp_path, monkeypatch):
    check_dir = tmp_path / "sub"
    check_dir.mkdir()
    _write_script(check_dir / "tool", "echo from-check-cwd")
    server_dir = tmp_path / "server"
    server_dir.mkdir()
    _write_script(server_dir / "tool", "echo from-server-cwd")
    monkeypatch.chdir(server_dir)

    res = _run(["./tool"], cwd=check_dir)
    assert res.ok is True
    assert "from-check-cwd" in res.stdout
    assert "from-server-cwd" not in res.stdout


@posix_only
def test_relative_executable_missing_from_check_cwd_is_not_found(tmp_path, monkeypatch):
    check_dir = tmp_path / "sub"
    check_dir.mkdir()
    server_dir = tmp_path / "server"
    server_dir.mkdir()
    _write_script(server_dir / "tool", "echo from-server-cwd")
    monkeypatch.chdir(server_dir)

    with pytest.raises(ExecutableNotFound):
        _run(["./tool"], cwd=check_dir)


# ---------------------------------------------------------------- helpers

def _run(argv, *, cwd, timeout=30, max_output_chars=20000):
    return asyncio.run(
        run_command(argv, cwd=cwd, timeout=timeout, max_output_chars=max_output_chars)
    )


def _write_script(path, body):
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    os.chmod(path, 0o755)
