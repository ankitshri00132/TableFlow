"""Verify a source-only clean setup in an ignored directory; preserve all DB volumes.

Copies tracked and untracked non-ignored source to verify the working tree before commit.
Runs installs, migrations, quality checks and browser tests with fresh local databases.
Requires pinned uv/Node on PATH and a running Docker Linux engine.
"""

import os
import shutil
import socket
import subprocess
from pathlib import Path
from secrets import token_hex

ROOT = Path(__file__).resolve().parents[1]


def available_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def main() -> None:
    label = token_hex(4)
    destination = ROOT / ".local" / ("clean-check-" + label)
    source = (
        subprocess.check_output(
            [
                "git",
                "-c",
                f"safe.directory={ROOT.as_posix()}",
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
            ],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    for entry in source:
        if not entry or not (ROOT / entry).is_file():
            continue
        target = destination / entry
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / entry, target)
    env = {
        **os.environ,
        "COMPOSE_PROJECT_NAME": "tableflow-clean-" + label,
        "NEXT_TELEMETRY_DISABLED": "1",
    }

    def run(*args: str) -> None:
        executable = shutil.which(args[0]) or args[0]
        print("CHECK:", " ".join(args), flush=True)
        subprocess.run([executable, *args[1:]], cwd=destination, env=env, check=True)

    uv = shutil.which("uv")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not uv or not npm:
        raise SystemExit("Pinned uv and npm must be on PATH.")
    run(uv, "sync", "--project", "backend", "--frozen")
    python = str(
        destination
        / "backend"
        / ".venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    run(python, "scripts/init_env.py")
    dev_port, test_port = available_port(), available_port()
    if dev_port == test_port:
        raise SystemExit("Port collision; rerun the clean check.")
    env_file = destination / ".env"
    content = env_file.read_text(encoding="utf-8")
    content = content.replace("POSTGRES_PORT=5432", f"POSTGRES_PORT={dev_port}")
    content = content.replace(
        "TEST_POSTGRES_PORT=5433", f"TEST_POSTGRES_PORT={test_port}"
    )
    content = content.replace(":5432/tableflow", f":{dev_port}/tableflow")
    content = content.replace(":5433/tableflow_test", f":{test_port}/tableflow_test")
    env_file.write_text(content, encoding="utf-8")
    try:
        run(
            "docker",
            "compose",
            "--profile",
            "test",
            "up",
            "-d",
            "--wait",
            "db",
            "db-test",
        )
        run(python, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head")
        run(python, "-m", "alembic", "-c", "backend/alembic.ini", "check")
        run(python, "-m", "ruff", "check", "backend", "scripts")
        run(python, "-m", "ruff", "format", "--check", "backend", "scripts")
        run(
            python,
            "-m",
            "mypy",
            "--config-file",
            "backend/pyproject.toml",
            "backend/app",
        )
        run(python, "-m", "pytest", "backend/tests/unit", "backend/tests/integration")
        run(npm, "--prefix", "frontend", "ci", "--strict-peer-deps")
        run(npm, "--prefix", "frontend", "run", "lint")
        run(npm, "--prefix", "frontend", "run", "typecheck")
        run(npm, "--prefix", "frontend", "run", "test:unit")
        run(npm, "--prefix", "frontend", "run", "build")
        run(npm, "--prefix", "frontend", "run", "test:e2e")
    finally:
        run("docker", "compose", "--profile", "test", "stop")
    print(
        "Clean-source verification passed. Evidence directory:",
        destination.relative_to(ROOT),
    )
    print("Stopped verification containers; their synthetic DB volumes are preserved.")


if __name__ == "__main__":
    main()
