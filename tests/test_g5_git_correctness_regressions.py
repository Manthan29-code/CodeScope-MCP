import asyncio
import shutil
import subprocess
import pytest

from services.git_service import GitService


@pytest.fixture
def repo(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git not installed")

    def run(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    run("init", "-q")
    run("config", "user.name", "tester")
    run("config", "user.email", "tester@example.com")
    run("config", "commit.gpgsign", "false")
    (tmp_path / "a.txt").write_text("one\n", encoding="utf-8")
    run("add", ".")
    run("commit", "-qm", "init")
    return tmp_path


# ---------------------------------------------------------------- C26: shared write lock

def test_instances_for_same_repo_share_write_lock(repo):
    assert GitService(repo)._lock() is GitService(repo)._lock()


def test_instances_for_different_repos_do_not_share_write_lock(repo, tmp_path_factory):
    other = tmp_path_factory.mktemp("other")
    assert GitService(repo)._lock() is not GitService(other)._lock()


def test_write_lock_serialises_fresh_instances_for_same_repo(repo):
    async def scenario():
        first = GitService(repo)
        second = GitService(repo)
        events = []

        async def hold(svc, label):
            async with svc._lock():
                events.append(f"{label}-in")
                await asyncio.sleep(0.05)
                events.append(f"{label}-out")

        await asyncio.gather(hold(first, "a"), hold(second, "b"))
        return events

    events = asyncio.run(scenario())
    assert events in (["a-in", "a-out", "b-in", "b-out"], ["b-in", "b-out", "a-in", "a-out"])


# ---------------------------------------------------------------- C37: git_log framing

def test_log_subject_containing_record_separators_is_not_forged(repo):
    forged = "fake\x1e" + "a" * 40 + "\x1fattacker\x1f2000-01-01T00:00:00Z\x1fforged"
    subprocess.run(["git", "commit", "--allow-empty", "-qm", forged], cwd=repo, check=True, capture_output=True)

    log = asyncio.run(GitService(repo).log(limit=10))

    assert len(log) == 2
    assert log[0].subject == forged
    assert log[0].author == "tester"
    assert log[1].subject == "init"


def test_log_subject_with_stray_record_separator_does_not_fail(repo):
    subject = "stray \x1e separator"
    subprocess.run(["git", "commit", "--allow-empty", "-qm", subject], cwd=repo, check=True, capture_output=True)

    log = asyncio.run(GitService(repo).log(limit=10))

    assert [c.subject for c in log] == [subject, "init"]
