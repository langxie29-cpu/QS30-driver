"""Host adapters. All task code is executed through the existing XL sandbox."""
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
STATE = Path(os.environ.get("XL_HARNESS_STATE", PROJECT / "work/runtime")).resolve()
XL = Path(os.environ.get("XL_ROOT", Path.home() / "Documents/Codex/2026-12-06-linux-agent/xl"))
GUI = Path(os.environ.get("XL_GUI_ROOT", PROJECT / "work/gui-root/usr"))
sys.path.insert(0, str(XL / "bin"))
from xl_orc_sandbox import mounts, run, stop_unit, tool_mount
from xl_orc_provider import configured_credential
from xl_orc_protocol import safe_content

os.umask(0o077)


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def record(path, value):
    temp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    with temp.open("xb") as stream:
        stream.write(value if isinstance(value, bytes) else (json_text(value) + "\n").encode())
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def credential(vendor):
    if vendor == "deepseek":
        return configured_credential()
    path = Path.home() / ".config/xl/glm.key"
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("GLM credential file must be owner-only")
        key = stream.read(513).strip()
    if not re.fullmatch(rb"[a-zA-Z0-9._-]{16,512}", key):
        raise ValueError("Invalid GLM credential format")
    return key.decode("ascii")


def sandbox(unit, directory, argv, timeout, cancel, prefix, readonly=False, gui=False):
    workspace = readonly if isinstance(readonly, Path) else directory / "work"
    identity = directory / "identity"
    identity.mkdir(exist_ok=True)
    for name, data in (
        ("passwd", f"worker:x:{os.getuid()}:{os.getgid()}:XL worker:/tmp/home:/usr/bin/bash\n"),
        ("group", f"worker:x:{os.getgid()}:\n"),
    ):
        (identity / name).write_text(data)
    args = [*mounts(cwd="/work", writable_bytes=(256 if gui else 16) * 1024**2), *tool_mount()]
    if GUI.is_dir():
        args += ["--ro-bind", str(GUI), "/gui"]
    packaged = XL / "state/bootstrap-003-tools/root/usr/share/kicad"
    footprints = Path(os.environ.get("XL_KICAD_FOOTPRINTS",
                      XL / "artifacts/orchestration/CAMPAIGN-006/kicad/usr/share/kicad/footprints"))
    if packaged.is_dir():
        # KiCad and Debian FreeCAD use compiled data paths. Build a read-only
        # view of host share data with the extracted package paths inserted.
        args += ["--tmpfs", "/usr/share"]
        for source in sorted(Path("/usr/share").iterdir()):
            if source.name not in ("kicad", "freecad") and source.exists():
                args += ["--ro-bind", str(source.resolve()), str(source)]
        args += ["--dir", "/usr/share/kicad"]
        for source in sorted(packaged.iterdir()):
            args += ["--ro-bind", str(source), "/usr/share/kicad/" + source.name]
        for source, target in ((footprints, "/usr/share/kicad/footprints"),
                               (GUI / "share/kicad/symbols", "/usr/share/kicad/symbols"),
                               (GUI / "share/freecad", "/usr/share/freecad")):
            if source.is_dir():
                args += ["--ro-bind", str(source), target]
    # Mount host runtime data selectively. No host home, sockets, or network.
    args += ["--dir", "/etc", "--ro-bind", "/etc/fonts", "/etc/fonts",
             "--ro-bind", "/etc/ssl", "/etc/ssl",
             "--ro-bind", "/etc/machine-id", "/etc/machine-id",
             "--ro-bind", str(identity / "passwd"), "/etc/passwd",
             "--ro-bind", str(identity / "group"), "/etc/group",
             "--tmpfs", "/dev/shm",
             "--setenv", "PATH", "/labtools/bin:/usr/bin:/bin",
             "--setenv", "LD_LIBRARY_PATH", "/labtools/lib/x86_64-linux-gnu:/labtools/lib:/gui/lib/x86_64-linux-gnu:/gui/lib",
             "--setenv", "GIT_CONFIG_NOSYSTEM", "1",
             "--setenv", "GIT_CONFIG_GLOBAL", "/dev/null",
             "--setenv", "KICAD9_SYMBOL_DIR", "/usr/share/kicad/symbols",
             "--setenv", "KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints",
             "--setenv", "KICAD9_3DMODEL_DIR", "/usr/share/kicad/3dmodels",
             "--setenv", "KICAD9_TEMPLATE_DIR", "/usr/share/kicad/template",
             "--setenv", "PYTHONPATH", "/labtools/lib/python3/dist-packages",
             "--ro-bind", str(directory / "policy"), "/policy",
             "--ro-bind", str(directory / "upstream"), "/upstream",
             "--bind", str(directory / "results"), "/results",
             "--ro-bind" if readonly else "--bind", str(workspace), "/work", "--", *argv]
    cpus = sorted(os.sched_getaffinity(0))
    result = run(unit, args, timeout, cpus, cancel=cancel, capture=(directory, prefix),
                 **({"file_limit": 128 * 1024**2, "fd_limit": 512, "task_limit": 128} if gui else {}))
    return {"status": result.status, "exit": result.returncode, "seconds": result.elapsed_seconds,
            "unit": unit, "stdout": result.stdout.decode(errors="replace")[-6500:],
            "stderr": result.stderr.decode(errors="replace")[-4500:]}


def git(args, *, repo=None, directory=None, data=None):
    cmd = ["/usr/bin/git", "-c", "core.hooksPath=/dev/null", "-c", "core.attributesFile=/dev/null",
           "-c", "user.name=XL Harness", "-c", "user.email=xl@lab.invalid"]
    if repo:
        cmd += ["-C", str(repo)]
    if directory:
        cmd += ["-C", str(directory / "work"), "--git-dir", str(directory / "git"),
                "--work-tree", str(directory / "work")]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_NO_LAZY_FETCH": "1"}
    result = subprocess.run([*cmd, *args], input=data, capture_output=True, timeout=40, env=env)
    if result.returncode:
        raise ValueError("git " + args[0] + ": " + result.stderr.decode(errors="replace")[:650])
    return result.stdout


def bounded_file(root, relative, limit):
    # A worker can author symlinks. Never dereference extensions outside its tree.
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("File path escapes task workspace")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
            raise ValueError("Expected a bounded regular task file")
        return stream.read(limit + 1)
