"""Gets everything ready and starts the app. start_windows.bat and start_mac.command look for Python and then run this file.

The first start makes a private Python environment (.venv), installs the packages there and tests them. Nothing else on the
computer is changed. Later starts skip all that. An interrupted or broken installation is noticed and repaired.

    python tools/start.py [options for Streamlit]        python tools/start.py --setup-only        only install and test"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".venv")
STAMP = os.path.join(ENV, "ready.json")                  # written last, after everything was installed and tested
LOG = os.path.join(ROOT, "setup.log")
WINDOWS = os.name == "nt"
PYTHON = os.path.join(ENV, "Scripts", "python.exe") if WINDOWS else os.path.join(ENV, "bin", "python")
LISTS = ["requirements-lock.txt", "requirements.txt"]    # the tested versions first; newer or older ones only if those do not exist for this computer
TEST = "import streamlit, numpy, cv2, onnxruntime, PIL, pillow_heif, fpdf, xlsxwriter"
NEED_GB = 1.5


class Problem(Exception):
    """something the user can solve; the text says how"""


def say(text):
    print("\n  " + text, flush=True)


def log(text):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def run(command, show=False):
    """-> (did it work, what it printed). Everything also goes into setup.log"""
    log("\n> " + " ".join(command))
    p = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lines, n = [], 0
    for line in p.stdout:
        lines.append(line)
        if show and line.startswith("Collecting "):
            n += 1
            print(f"    {n:2d}  {line.split()[1].replace('==', ' ')}", flush=True)
        elif show and line.startswith("Installing collected"):
            print("    Installing them, this takes a moment ...", flush=True)
    log("".join(lines))
    return p.wait() == 0, "".join(lines)


def fingerprint():
    """changes when the package lists, the Python version or the place of the folder change"""
    h = hashlib.sha256(json.dumps([sys.version_info[:2], ENV]).encode())
    for name in LISTS:
        with open(os.path.join(ROOT, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def ready():
    try:
        with open(STAMP, encoding="utf-8") as f:
            return json.load(f)["fingerprint"] == fingerprint() and os.path.exists(PYTHON)
    except (OSError, ValueError, KeyError):
        return False


def explain(output):
    """what went wrong, in plain words"""
    t = output.lower()
    if any(w in t for w in ("no space left", "not enough space", "errno 28")):
        return f"The disk is full. Free about {NEED_GB} GB and start again."
    if any(w in t for w in ("getaddrinfo", "name resolution", "newconnectionerror", "connection refused", "network is unreachable", "timed out", "connecttimeout", "proxyerror")):
        return "No internet connection, or a firewall blocks pypi.org. Check it and start again. What is already installed stays."
    if any(w in t for w in ("filename or extension is too long", "enoent", "long path")) and WINDOWS:
        return r"The folder path is too long for Windows. Move the folder to a short place such as C:\BlossomAI and start again."
    if any(w in t for w in ("permission denied", "access is denied", "errno 13", "winerror 5")):
        return "This folder may not be changed, or the app is still open in another window. Close it, or move the folder to your Documents, and start again."
    if "ensurepip" in t:
        return f"A part of Python is missing. On Ubuntu and Debian: sudo apt install python{sys.version_info[0]}.{sys.version_info[1]}-venv   Then start again."
    return "The installation failed. Start again; if it fails once more, send the file setup.log to the person who gave you the project."


def check_computer():
    if not (3, 10) <= sys.version_info[:2] <= (3, 13) or sys.maxsize < 2 ** 32:
        raise Problem("This needs Python 3.10 to 3.13 (64 bit). Get it from https://www.python.org/downloads/")
    if shutil.disk_usage(ROOT).free < NEED_GB * 1e9:
        raise Problem(explain("no space left"))


def make_env():
    works = os.path.exists(PYTHON) and run([PYTHON, "-c", f"import sys, pip; sys.exit(sys.version_info[:2] != {sys.version_info[:2]})"])[0]
    if works:
        return
    if os.path.isdir(ENV):                               # half made, moved, or its Python was removed
        shutil.rmtree(ENV, ignore_errors=True)
    ok, out = run([sys.executable, "-m", "venv", ENV])
    if not ok:
        raise Problem(explain(out))


def install():
    pip = [PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--retries", "5", "--timeout", "60"]
    ok, out = run(pip + ["--only-binary", ":all:", "-r", LISTS[0]], show=True)
    if not ok and "no matching distribution" in out.lower():
        log("the tested versions do not exist for this computer, taking the closest ones")
        ok, out = run(pip + ["--prefer-binary", "-r", LISTS[1]], show=True)
    if not ok:
        raise Problem(explain(out))


def test():
    ok, out = run([PYTHON, "-c", TEST])
    if not ok and WINDOWS and "dll load failed" in out.lower() and shutil.which("winget"):
        say("A Microsoft library is missing. Windows may ask for permission to install it.")
        run(["winget", "install", "--exact", "--id", "Microsoft.VCRedist.2015+.x64", "--silent", "--accept-package-agreements", "--accept-source-agreements"])
        ok, out = run([PYTHON, "-c", TEST])
    if not ok and "dll load failed" in out.lower():
        raise Problem("A Microsoft library is missing. Install https://aka.ms/vs/17/release/vc_redist.x64.exe and start again.")
    if not ok:
        shutil.rmtree(ENV, ignore_errors=True)           # the next start begins from zero
        raise Problem(explain(out))


def setup():
    if ready():
        return
    if os.path.exists(LOG):
        os.remove(LOG)
    log(f"{time.ctime()}\n{sys.version}\n{sys.platform}\n{ROOT}")
    t = time.time()
    say("First start: getting everything ready. This happens only once and takes 2 to 10 minutes.")
    check_computer()
    say("[1/3] Making a private place for the packages ...")
    make_env()
    say("[2/3] Downloading and installing the packages (about 250 MB) ...")
    install()
    say("[3/3] Testing ...")
    test()
    with open(STAMP, "w", encoding="utf-8") as f:
        json.dump(dict(fingerprint=fingerprint(), python=sys.version.split()[0], made=time.ctime()), f)
    say(f"Everything is ready ({max(1, round((time.time() - t) / 60))} min).")


def main(args):
    try:
        setup()
        if "--setup-only" in args:
            return 0
        say("BlossomAI opens in your browser. Keep this window open. Close it to stop the app.")
        only_here = [] if any(a.startswith("--server.address") for a in args) else ["--server.address", "localhost"]      # not visible in the Wi-Fi, so Windows shows no firewall question
        return subprocess.call([PYTHON, "-m", "streamlit", "run", "app.py"] + only_here + args, cwd=ROOT)
    except Problem as e:
        say(f"PROBLEM: {e}")
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
