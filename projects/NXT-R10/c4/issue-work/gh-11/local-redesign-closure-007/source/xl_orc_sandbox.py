"""Ephemeral bubblewrap and systemd user cgroup execution."""
from dataclasses import dataclass
import os
from pathlib import Path
import selectors
import subprocess
import time

SYSTEMD = "/usr/bin/systemd-run"
SYSTEMCTL = "/usr/bin/systemctl"
BWRAP = "/usr/bin/bwrap"
STREAM_LIMIT = 1024 * 1024


@dataclass
class Execution:
    status: str
    returncode: int | None
    stdout: bytes
    stderr: bytes
    unit: str
    elapsed_seconds: float


def mounts(cwd="/output", writable_bytes=16 * 1024**2):
    return [BWRAP, "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent", "--new-session",
            "--cap-drop", "ALL", "--clearenv", "--ro-bind", "/usr", "/usr",
            "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
            "--size", str(writable_bytes), "--tmpfs", "/tmp",
            "--size", str(writable_bytes), "--tmpfs", "/output",
            "--dir", "/tmp/home", "--setenv", "HOME", "/tmp/home",
            "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8",
            "--setenv", "QT_QPA_PLATFORM", "offscreen", "--setenv", "OPENBLAS_NUM_THREADS", "1",
            "--chdir", cwd]


def running(unit):
    state = subprocess.run([SYSTEMCTL, "--user", "show", "-p", "ActiveState", "--value", unit],
                           capture_output=True, text=True, timeout=5)
    if state.stdout.strip() in {"inactive", "failed"}:
        return False
    if state.returncode == 0 and state.stdout.strip():
        return True
    raise ValueError("cannot verify worker cgroup state")


def stop_unit(unit):
    subprocess.run([SYSTEMCTL, "--user", "stop", unit], capture_output=True, timeout=8)
    if running(unit):
        raise ValueError("worker cgroup is still active after stop")


def run(unit, command, timeout, cpu_ids, cancel=lambda: False, capture=None, stdin=None,
        *, file_limit=16 * 1024**2, fd_limit=128, task_limit=64):
    argv = [SYSTEMD, "--user", "--pipe", "--wait", "--collect", "--quiet",
            f"--unit={unit}", "-p", "MemoryMax=2560M", "-p", "MemorySwapMax=0",
            "-p", f"TasksMax={task_limit}", "-p", "KillMode=control-group", "-p", "TimeoutStopSec=2",
            "-p", f"RuntimeMaxSec={timeout + 4}", "-p", "LimitCORE=0", "-p", f"LimitNOFILE={fd_limit}",
            "-p", f"LimitFSIZE={file_limit}",
            "-p", "CPUAffinity=" + " ".join(map(str, cpu_ids)), *command]
    started = time.monotonic()
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    status = "EXIT"
    if cancel():
        return Execution("CANCELLED", None, b"", b"", unit, 0)
    streams = {}
    if capture:
        directory, prefix = capture
        streams = {name: (directory / f"{prefix}.{name}").open("xb", buffering=0) for name in buffers}
    proc = None
    feed = stdin.open("rb") if stdin else None
    try:
        proc = subprocess.Popen(argv, stdin=feed or subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True)
        with selectors.DefaultSelector() as selector:
            for name in buffers:
                selector.register(getattr(proc, name), selectors.EVENT_READ, name)
            while selector.get_map():
                if cancel():
                    status = "CANCELLED"
                elif time.monotonic() - started >= timeout:
                    status = "TIMEOUT"
                if status != "EXIT":
                    break
                for key, _ in selector.select(0.1):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    buffer = buffers[key.data]
                    room = STREAM_LIMIT - len(buffer)
                    buffer.extend(chunk[:room])
                    if streams:
                        streams[key.data].write(chunk[:room])
                    if len(chunk) > room:
                        status = "OUTPUT_LIMIT"
                        break
        if status == "EXIT":
            try:
                proc.wait(timeout=max(0.1, timeout - (time.monotonic() - started)))
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
    finally:
        if proc is not None and proc.poll() is None:
            # Kill the registered unit, then reap the local systemd-run client.
            stop_unit(unit)
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        # systemd-run can finish before a unit is collected. Confirm the whole cgroup stopped.
        if running(unit):
            stop_unit(unit)
        if feed is not None:
            feed.close()
        for name in buffers:
            if proc is not None:
                getattr(proc, name).close()
            if name in streams:
                os.fsync(streams[name].fileno())
                streams[name].close()
    return Execution(status, proc.returncode, bytes(buffers["stdout"]), bytes(buffers["stderr"]),
                     unit, round(time.monotonic() - started, 3))


def tool_mount():
    project = Path(__file__).resolve().parent.parent
    tools = project / "state/bootstrap-003-tools/root/usr"
    return ["--ro-bind", str(tools), "/labtools",
            "--setenv", "LD_LIBRARY_PATH", "/labtools/lib/x86_64-linux-gnu:/labtools/lib"] if tools.is_dir() else []
