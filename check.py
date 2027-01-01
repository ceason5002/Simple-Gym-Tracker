"""Every check, in one command. Run it at the end of each phase and before a pull request is opened or merged.

    python -m pip install -r requirements-dev.txt      (once)
    python check.py

GitHub runs the same file on every pull request (.github/workflows/checks.yml). Stops at the first failure.
"""
import os
import subprocess
import sys
import time

MANAGE = ["manage.py"]
TESTING = ["--settings=config.test_settings", "--noinput"]
STEPS = [
    ("Unused or undefined names", ["-m", "pyflakes", "tracker", "e2e", "check.py"]),
    ("Django's own checks", [*MANAGE, "check"]),
    ("Migrations match the models", [*MANAGE, "makemigrations", "--check", "--dry-run"]),
    ("Unit and integration tests", [*MANAGE, "test", "tracker", "--parallel", *TESTING]),
    ("End-to-end tests in Chrome", [*MANAGE, "test", "e2e", *TESTING]),
]


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for name, args in STEPS:
        print(f"\n== {name}", flush=True)
        start = time.monotonic()
        if subprocess.run([sys.executable, "-W", "ignore", *args]).returncode:
            sys.exit(f"\nFAILED: {name}. Fix this before finishing the phase or opening a pull request.")
        print(f"   passed in {time.monotonic() - start:.0f}s", flush=True)
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
