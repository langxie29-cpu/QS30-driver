"""DeepSeek Harness discovery and a bounded provider Messages broker."""
from contextlib import contextmanager
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import re
import shutil
import sqlite3
import socket
import socketserver
import stat
import subprocess
import tempfile
import threading

from xl_orc_protocol import ROOT, decode, encode, json_file
from xl_orc_sandbox import mounts

REGISTRY = ROOT / "orchestration/providers.json"
HARNESS = Path.home() / ".local/opt/deepseek-harness"
MAX_PROVIDER_RESPONSE_BYTES = 1024 * 1024


def find_harness():
    dsh = shutil.which("dsh")
    if dsh:
        real = Path(dsh).resolve()
        for parent in real.parents:
            if (parent / "node_modules/@deepseek-ai/dsh/lib/bin.js").is_file() and (
                    parent / "runtime/node_modules/.bin/node").is_file():
                return parent
    return HARNESS


def registry():
    return json_file(REGISTRY)


def doctor():
    base = find_harness()
    node = base / "runtime/node_modules/.bin/node"
    dsh = base / "node_modules/@deepseek-ai/dsh/lib/bin.js"
    binary = [str(node), str(dsh)]
    probes = {"discovered": str(dsh), "path_command": shutil.which("dsh"),
              "headless_profile": "headless", "configured_credential_present": (
                  Path.home() / ".dsh/.credentials.yaml").is_file(),
              "credential_authenticated": None, "account_spend_limit": None}
    if not node.is_file() or not dsh.is_file():
        return {**probes, "ready": False}
    try:
        version = subprocess.run([*binary, "--version"], capture_output=True, text=True,
                                 timeout=6, check=True).stdout.strip()
        help_text = subprocess.run([*binary, "--profile", "headless", "--help"],
                                   capture_output=True, text=True, timeout=8, check=True).stdout
        # Never emit or persist composed configuration. Extract only these two scalar values.
        config = subprocess.run([*binary, "--profile", "headless", "--dump-config"],
                                capture_output=True, text=True, timeout=8, check=True).stdout
        block = re.search(r"(?ms)^- id: agent-default-model\n(.*?)(?=^- id:|\Z)", config)
        defaults = dict(re.findall(r"(?m)^    (provider|model): ([a-z0-9._-]+)$",
                                   block.group(1) if block else ""))
    except (subprocess.SubprocessError, OSError):
        return {**probes, "ready": False}
    settings = registry()["deepseek"]
    flags = [flag for flag in ("--json", "--permission-mode", "--approval-policy") if flag in help_text]
    return {**probes, "version": version, "node": str(node.resolve()), "flags": flags,
            "credentials": "metadata only", "input": "stdin", "cwd": "isolated process cwd",
            "output": "JSONL stdout", "configuration": defaults,
            "ready": version == settings["version"] and len(flags) == 3 and defaults == {
                "provider": settings["provider"], "model": settings["model"]}}


def configured_credential():
    path = Path.home() / ".dsh/.credentials.yaml"
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("configured Harness credential file must be owner-only")
    root = find_harness()
    script = '''
        import { readFile } from "node:fs/promises";
        import { pathToFileURL } from "node:url";
        const [library, file] = process.argv.slice(1);
        const { parseCredentialsDocument } = await import(pathToFileURL(library));
        const data = parseCredentialsDocument(await readFile(file, "utf8"), file);
        const value = data.refs.get("DEEPSEEK_API_KEY");
        if (typeof value === "string") process.stdout.write(value);
    '''
    parser = root / "node_modules/@deepseek-ai/dsh-credentials-local/lib/index.js"
    try:
        result = subprocess.run([str(root / "runtime/node_modules/.bin/node"), "--input-type=module",
                                 "-e", script, str(parser), str(path)], capture_output=True, timeout=8,
                                check=True, env={"PATH": "/usr/bin:/bin"})
    except (OSError, subprocess.SubprocessError):
        raise ValueError("configured Harness credential could not be resolved") from None
    return credential_value(result.stdout)


def credential_value(raw):
    if not re.fullmatch(rb"[a-zA-Z0-9_-]{12,512}", raw):
        raise ValueError("invalid provider credential input")
    return raw.decode()


def catalog_status():
    # Provider's authenticated model discovery is a metadata GET, with no generation request.
    result = {"http_status": None, "credential_authenticated": None,
              "configured_model_listed": None}
    conn = http.client.HTTPSConnection("api.deepseek.com", timeout=8)
    try:
        key = configured_credential()
        conn.request("GET", "/models", headers={"x-api-key": key, "accept": "application/json"})
        response = conn.getresponse()
        result["http_status"] = response.status
        if response.status == 200:
            models = decode(response.read(256 * 1024))["data"]
            result["credential_authenticated"] = True
            result["configured_model_listed"] = any(
                item.get("id") == registry()["deepseek"]["model"] for item in models)
        elif response.status in (401, 403):
            result["credential_authenticated"] = False
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        result["error"] = "configured credential or provider metadata unavailable"
    finally:
        conn.close()
    return result


def harness_command(root, socket_path, output_bytes=16 * 1024**2):
    harness = find_harness()
    return [*mounts(writable_bytes=output_bytes),
            "--ro-bind", str(root), "/input",
            "--ro-bind", str(harness / "runtime/node_modules"), "/harness/runtime/node_modules",
            "--ro-bind", str(harness / "node_modules"), "/harness/node_modules",
            "--ro-bind", str(socket_path), "/broker.sock",
            "--ro-bind", str(ROOT / "orchestration/harness_bridge.py"), "/bridge.py",
            "--ro-bind", str(ROOT / "orchestration/worker-patch.yml"), "/policy/worker-patch.yml",
            "--", "/usr/bin/python3", "-I", "/bridge.py"]


def harness_result(raw):
    text = []
    tools = []
    ended = False
    for line in raw.splitlines():
        event = decode(line)
        if event["type"] == "text":
            text.append(event["text"])
        elif event["type"] == "tool_call":
            tools.append(event["tool"])
        elif event["type"] == "final" and event.get("reason", {}).get("kind") == "completed":
            ended = True
    if not ended or not text:
        raise ValueError("incomplete Harness event stream")
    if tools:
        raise ValueError("Harness emitted an unauthorized tool call")
    return decode("".join(text))


def usage(data):
    counts = {}
    stopped = False
    for line in data.splitlines():
        if not line.startswith(b"data: "):
            continue
        try:
            event = decode(line[6:])
        except ValueError:
            return None
        if not isinstance(event, dict):
            return None
        kind = event.get("type")
        stopped |= kind == "message_stop"
        delta = event.get("message", {}).get("usage", {}) if kind == "message_start" else event.get("usage", {})
        for field in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
            if type(delta.get(field)) is int and 0 <= delta[field] <= 10**9:
                counts[field] = delta[field]
    if not stopped or not {"input_tokens", "output_tokens"} <= counts.keys():
        return None
    return {name: counts.get(name) for name in ("input_tokens", "output_tokens",
                                                "cache_read_input_tokens", "cache_creation_input_tokens")}


def mock_sse(envelope, model):
    message = {"id": "msg_xl_offline", "type": "message", "role": "assistant", "content": [],
               "model": model, "stop_reason": None, "stop_sequence": None,
               "usage": {"input_tokens": 0, "output_tokens": 0,
                         "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}
    events = [
        {"type": "message_start", "message": message},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0,
         "delta": {"type": "text_delta", "text": encode(envelope).decode()}},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
         "usage": {"output_tokens": 0}},
        {"type": "message_stop"},
    ]
    return b"".join(b"event: " + event["type"].encode() + b"\ndata: "
                    + encode(event).replace(b"\n", b"") + b"\n\n" for event in events)


class BrokerHTTP(socketserver.UnixStreamServer, HTTPServer):
    def server_bind(self):
        # HTTPServer normally expects a host/port tuple for reverse lookup.
        socketserver.UnixStreamServer.server_bind(self)
        self.server_name, self.server_port = "localhost", 0

    def get_request(self):
        conn, address = super().get_request()
        conn.settimeout(4)
        return conn, address


@contextmanager
def broker(credential, model, cap, reserve, settle, deadline, mock=None):
    """Accept one in-flight request at a time, with accounting before HTTPS submission."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            return

        def reply(self, code, body, content_type="application/json"):
            self.send_response(code)
            self.send_header("content-Type", content_type)
            self.send_header("content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.reply(404, b'{"error":"only the Messages route is available"}')

        def do_POST(self):
            remote = None
            ticket = None
            http_status = None
            try:
                if self.path != "/v1/messages" or self.headers.get("Transfer-Encoding"):
                    raise ValueError("endpoint denied")
                length = int(self.headers["Content-Length"])
                if not 1 <= length <= 65536:
                    raise ValueError("request bytes exceed cap")
                body = decode(self.rfile.read(length))
                if body.get("model") != model or body.get("stream") is not True or body.get("tools"):
                    raise ValueError("model or tool scope denied")
                if any(block.get("type") != "text" for message in body["messages"]
                       for block in message["content"] if isinstance(message["content"], list)):
                    raise ValueError("only text inputs are authorized")
                body = {name: body[name] for name in ("model", "stream", "messages", "system", "thinking")
                        if name in body}
                body["max_tokens"] = cap
                if deadline() <= 0:
                    raise ValueError("request deadline exceeded")
                ticket = reserve()
                if mock is not None:
                    http_status, payload = 200, mock_sse(mock, model)
                else:
                    remote = http.client.HTTPSConnection("api.deepseek.com", timeout=min(8, deadline()))
                    remote.request("POST", "/anthropic/v1/messages", encode(body), headers={
                        "Content-Type": "application/json", "Accept": "text/event-stream",
                        "x-api-key": credential, "anthropic-version": "2023-06-01",
                    })
                    response = remote.getresponse()
                    http_status, parts, total = response.status, [], 0
                    while deadline() > 0:
                        part = response.read1(32768)
                        if not part:
                            break
                        total += len(part)
                        if total > MAX_PROVIDER_RESPONSE_BYTES:
                            raise ValueError("provider response exceeds cap")
                        parts.append(part)
                    if deadline() <= 0:
                        raise TimeoutError("provider deadline exceeded")
                    payload = b"".join(parts)
                counts = usage(payload) if http_status == 200 else None
                settle(ticket, http_status, counts)
                ticket = None
                self.reply(200, payload, "text/event-stream") if http_status == 200 else self.reply(
                    502, b'{"error":"upstream rejected the request"}')
            except (OSError, ValueError, TypeError, AttributeError, KeyError,
                    http.client.HTTPException, sqlite3.Error):
                if ticket is not None:
                    settle(ticket, http_status, None)
                try:
                    self.reply(400, b'{"error":"request denied or interrupted"}')
                except OSError:
                    pass
            finally:
                if remote is not None:
                    remote.close()

    # Short Unix socket pathname and mode 0700. No credential or raw exchange is persisted here.
    with tempfile.TemporaryDirectory(prefix="xl-orc-") as temp:
        os.chmod(temp, stat.S_IRWXU)
        path = Path(temp) / "messages.sock"
        with BrokerHTTP(str(path), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True, kwargs={"poll_interval": 0.1})
            thread.start()
            try:
                yield path
            finally:
                server.shutdown()
                thread.join()
