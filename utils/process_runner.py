"""Cross-platform subprocess runner. Never uses a shell."""
from __future__ import annotations

import asyncio
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

IS_WINDOWS = sys.platform.startswith("win")

# Seconds granted after the process tree has been killed, for the process to be reaped
# and for the pipe readers to finish.
_KILL_GRACE_S = 5.0
_READ_CHUNK = 64 * 1024


class ExecutableNotFound(RuntimeError):
    """A required executable is not on PATH."""


@dataclass(frozen=True)
class RunResult:
    argv: List[str]
    exit_code: Optional[int]
    stdout: str
    stderr: str
    duration_s: float
    timed_out: bool
    truncated: bool

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


def resolve_executable(name: str) -> str:
    """Resolve an executable on PATH. On Windows this honours PATHEXT (.exe, .cmd, .bat)."""
    found = shutil.which(name)
    if not found:
        raise ExecutableNotFound(f"'{name}' was not found on PATH")
    return found


def _has_directory_part(name: str) -> bool:
    return "/" in name or os.sep in name or (os.altsep is not None and os.altsep in name)


def resolve_check_executable(name: str, cwd) -> str:
    """Resolve argv[0] for a check.

    A name with a directory part (for example ``./bin/lint``) is relative to the check's
    working directory, so it is resolved there, not against the server's own working
    directory. A bare name is looked up on PATH as before.
    """
    if not _has_directory_part(name):
        return resolve_executable(name)
    found = shutil.which(os.path.join(str(cwd), name))
    if not found:
        raise ExecutableNotFound(f"'{name}' was not found in '{cwd}'")
    return found


def truncate_middle(text: str, limit: int) -> Tuple[str, bool]:
    """Keep the head and tail of long output, which is where errors usually are."""
    if limit <= 0 or len(text) <= limit:
        return text, False
    half = limit // 2
    omitted = len(text) - 2 * half
    return f"{text[:half]}\n... [{omitted} characters omitted] ...\n{text[-half:]}", True


class _OutputCapture:
    """Keeps the head and tail of a stream while it is being read.

    Memory stays bounded by ``limit`` bytes per stream however much the process writes.
    The byte counts are the same as ``truncate_middle`` on ASCII output; for multi-byte
    text the omitted count is in bytes.
    """

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._head_cap = limit // 2
        self._tail_cap = limit - self._head_cap
        self._head = bytearray()
        self._tail = bytearray()
        self._total = 0
        self._lock = threading.Lock()

    def feed(self, chunk: bytes) -> None:
        with self._lock:
            self._total += len(chunk)
            if self._limit <= 0:            # no cap requested, as truncate_middle
                self._head += chunk
                return
            room = self._head_cap - len(self._head)
            if room > 0:
                self._head += chunk[:room]
                chunk = chunk[room:]
            if chunk:
                self._tail += chunk
                excess = len(self._tail) - self._tail_cap
                if excess > 0:
                    del self._tail[:excess]

    def render(self) -> Tuple[str, bool]:
        with self._lock:
            head, tail, total = bytes(self._head), bytes(self._tail), self._total
        if self._limit <= 0 or total <= self._limit:
            return (head + tail).decode("utf-8", errors="replace"), False
        omitted = total - len(head) - len(tail)
        head_text = head.decode("utf-8", errors="replace")
        tail_text = tail.decode("utf-8", errors="replace")
        return f"{head_text}\n... [{omitted} characters omitted] ...\n{tail_text}", True


def base_env(extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    env = dict(os.environ)
    env.update({"NO_COLOR": "1", "PYTHONIOENCODING": "utf-8", "CI": "true"})
    if extra:
        env.update(extra)
    return env


def _kill_tree(proc: "subprocess.Popen[bytes]") -> None:
    """Kill the child and the processes still in its group or tree.

    POSIX: the child was started in its own session, so its group id equals its pid. The
    group is signalled even after the leader has exited, so members that outlived it are
    still reached. Processes that leave the group (setsid, setpgid, double fork into a new
    session) are not reached. Windows: taskkill /T reaches only the live tree at the time
    of the call.
    """
    try:
        if IS_WINDOWS:
            if proc.poll() is not None:
                return
            # taskkill ships with Windows and terminates the whole child tree.
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=10, check=False,
            )
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass


def _pump(stream, capture: _OutputCapture) -> None:
    """Read a pipe until EOF, keeping only the capped head and tail. Closes the stream."""
    try:
        fd = stream.fileno()
        while True:
            try:
                chunk = os.read(fd, _READ_CHUNK)
            except OSError:
                break
            if not chunk:
                break
            capture.feed(chunk)
    finally:
        try:
            stream.close()
        except OSError:
            pass


def _join_all(threads: List[threading.Thread], seconds: float) -> None:
    end = time.monotonic() + seconds
    for thread in threads:
        thread.join(max(0.0, end - time.monotonic()))


def _run_blocking(argv: List[str], cwd: str, env: Dict[str, str],
                  timeout: float, max_output_chars: int) -> RunResult:
    start = time.monotonic()
    deadline = start + timeout
    spawn_kwargs = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if IS_WINDOWS
        else {"start_new_session": True}   # own process group, so the tree can be killed
    )
    proc = subprocess.Popen(
        argv, cwd=cwd, env=env, shell=False,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        **spawn_kwargs,
    )
    out_capture = _OutputCapture(max_output_chars)
    err_capture = _OutputCapture(max_output_chars)
    readers = [
        threading.Thread(target=_pump, args=(proc.stdout, out_capture), daemon=True),
        threading.Thread(target=_pump, args=(proc.stderr, err_capture), daemon=True),
    ]
    for thread in readers:
        thread.start()

    timed_out = False
    try:
        proc.wait(timeout=timeout)
        # The child may have exited while a grandchild still holds a pipe open. That counts
        # as not finished, and the run is bounded by the same deadline.
        _join_all(readers, max(0.0, deadline - time.monotonic()))
        timed_out = any(thread.is_alive() for thread in readers)
    except subprocess.TimeoutExpired:
        timed_out = True
    if timed_out:
        _kill_tree(proc)
        try:
            proc.wait(timeout=_KILL_GRACE_S)
        except subprocess.TimeoutExpired:
            pass
        # A process that left the group can still hold a pipe. The readers are daemon threads,
        # so after the grace period the run returns with the output read so far.
        _join_all(readers, _KILL_GRACE_S)

    out_text, out_cut = out_capture.render()
    err_text, err_cut = err_capture.render()
    return RunResult(
        argv=argv, exit_code=proc.returncode, stdout=out_text, stderr=err_text,
        duration_s=round(time.monotonic() - start, 3),
        timed_out=timed_out, truncated=out_cut or err_cut,
    )


async def run_command(argv: Sequence[str], *, cwd, timeout: float = 30,
                      env: Optional[Mapping[str, str]] = None,
                      max_output_chars: int = 20000) -> RunResult:
    args = list(argv)
    args[0] = resolve_check_executable(args[0], cwd)
    return await asyncio.to_thread(
        _run_blocking, args, str(cwd), dict(env) if env else base_env(), timeout, max_output_chars
    )
