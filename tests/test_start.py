"""The double-click start: what it needs, how it repairs itself and what it says when something goes wrong"""
import importlib.util
import os
import re
import sys

import pytest

from flower_engine import APP_DIR


@pytest.fixture
def start(tmp_path, monkeypatch):
    """tools/start.py, working in an empty folder instead of this one"""
    spec = importlib.util.spec_from_file_location("start", os.path.join(APP_DIR, "tools", "start.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for name in m.LISTS:
        (tmp_path / name).write_bytes(open(os.path.join(APP_DIR, name), "rb").read())
    env = tmp_path / ".venv"
    monkeypatch.setattr(m, "ROOT", str(tmp_path))
    monkeypatch.setattr(m, "ENV", str(env))
    monkeypatch.setattr(m, "STAMP", str(env / "ready.json"))
    monkeypatch.setattr(m, "LOG", str(tmp_path / "setup.log"))
    monkeypatch.setattr(m, "PYTHON", str(env / os.path.relpath(m.PYTHON, os.path.join(APP_DIR, ".venv"))))
    return m


def names(path):
    return {re.split(r"[=><\[; ]", line)[0].lower().replace("_", "-") for line in open(os.path.join(APP_DIR, path), encoding="utf-8") if line.strip() and line[0] != "#"}


def test_the_tested_versions_cover_every_package():
    assert names("requirements.txt") <= names("requirements-lock.txt")
    assert all("==" in line for line in open(os.path.join(APP_DIR, "requirements-lock.txt"), encoding="utf-8") if line.strip() and line[0] != "#")


def test_first_start_then_quick_start(start, monkeypatch):
    calls = []
    monkeypatch.setattr(start, "check_computer", lambda: None)
    monkeypatch.setattr(start, "make_env", lambda: (os.makedirs(os.path.dirname(start.PYTHON)), open(start.PYTHON, "w").close(), calls.append("env")))
    monkeypatch.setattr(start, "install", lambda: calls.append("install"))
    monkeypatch.setattr(start, "test", lambda: calls.append("test"))
    assert not start.ready()
    assert start.main(["--setup-only"]) == 0 and calls == ["env", "install", "test"] and start.ready()
    assert start.main(["--setup-only"]) == 0 and len(calls) == 3                      # nothing to do any more
    with open(os.path.join(start.ROOT, "requirements.txt"), "a") as f:
        f.write("another-package\n")
    assert not start.ready()                                                          # an update with new packages installs again


def test_an_interrupted_installation_starts_again(start, monkeypatch):
    monkeypatch.setattr(start, "check_computer", lambda: None)
    monkeypatch.setattr(start, "make_env", lambda: os.makedirs(start.ENV, exist_ok=True))
    monkeypatch.setattr(start, "run", lambda *a, **k: (False, "NewConnectionError: getaddrinfo failed"))
    assert start.main(["--setup-only"]) == 1 and not start.ready()


def test_a_private_environment_from_another_computer_is_replaced(start):
    os.makedirs(os.path.join(start.ENV, "from_a_friend"))
    start.make_env()
    assert os.path.exists(start.PYTHON) and not os.path.exists(os.path.join(start.ENV, "from_a_friend"))
    assert start.run([start.PYTHON, "-c", "print('works')"]) == (True, "works\n")


@pytest.mark.parametrize("output, word", [("[Errno 28] No space left on device", "disk is full"), ("Failed to establish a new connection: getaddrinfo failed", "internet"), ("[Errno 13] Permission denied: 'x'", "Documents"),
                                          ("The virtual environment was not created because ensurepip is not available", "sudo apt install"), ("something else", "setup.log")])
def test_problems_are_explained(start, output, word):
    assert word in start.explain(output)


def test_full_disk_and_wrong_python(start, monkeypatch):
    monkeypatch.setattr(start.shutil, "disk_usage", lambda p: type("D", (), {"free": 10 ** 8}))
    with pytest.raises(start.Problem, match="full"):
        start.check_computer()
    monkeypatch.setattr(sys, "version_info", (3, 9, 1))
    with pytest.raises(start.Problem, match="3.10 to 3.13"):
        start.check_computer()


def test_the_app_is_only_visible_on_this_computer_and_asks_no_email(start, monkeypatch):
    seen = []
    monkeypatch.setattr(start, "setup", lambda: None)
    monkeypatch.setattr(start.subprocess, "call", lambda c, cwd: seen.append(c) or 0)
    start.main([])
    start.main(["--server.address", "0.0.0.0"])
    assert seen[0][-2:] == ["--server.address", "localhost"] and seen[1].count("--server.address") == 1
    assert "showEmailPrompt = false" in open(os.path.join(APP_DIR, ".streamlit", "config.toml"), encoding="utf-8").read()          # otherwise the very first start waits for an address in the black window


def test_start_files_use_the_same_steps():
    for name in ("start_windows.bat", "start_mac.command"):
        text = open(os.path.join(APP_DIR, name), encoding="utf-8").read()
        assert "start.py" in text and "app.py" in text and "python.org" in text
