"""Strict wire contracts for x.l orchestration."""
import hashlib
import json
import math
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "orchestration/schemas"
TASK_ID = re.compile(r"[A-Z][A-Z0-9]{1,23}-[A-Z0-9][A-Z0-9-]{0,31}")
WORD = re.compile(r"[a-z][a-z0-9_]{0,63}")
SEGMENT = re.compile(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*")
SECRET = re.compile(
    rb"-----BEGIN [A-Z ]*(?:PRIVATE KEY|PGP PRIVATE KEY BLOCK)-----|"
    rb"(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[0-9a-zA-Z_-]{20,}|"
    rb"(?:api[_-]?key|password|access[_-]?token)[\"']?\s*[:=]\s*[\"'][^\s\"']{12,}",
    re.I,
)
LIMITS = {"max_rounds": 3, "max_worker_sessions": 8, "max_parallel": 2,
          "max_storage_bytes": 2 * 1024**3, "max_cpu_workers": 4}
VERIFIERS = {
    "rc-spice": ("rc.cir", {"r_ohm", "c_farad", "sweep"}, {"relative_error", "points", "nominal_hz"}),
    "plate-cad": ("plate.scad", {"width_mm", "height_mm", "thickness_mm", "hole_radius_mm", "inset_mm"},
                  {"max_dim_error_mm", "holes", "closed_mesh", "bore_open", "volume_error_fraction"}),
    "content-sha256": (None, set(), {"files", "matches"}),
    "python-jsonl": ("module.py", set(), {"cases", "matches"}),
}
LIMIT_DOCUMENT = 2 * 1024**2
EXTRA_ATTEMPT_BYTES = 6 * 1024**2
ENVELOPE_BYTES = 2 * 1024**2
FORBIDDEN = [
    "Access credentials, owner files, other projects, Git metadata or host services",
    "Change scope, permissions, budget, acceptance criteria or global task state",
    "Push, install, schedule jobs, operate hardware, purchase or contact third parties",
    "Claim validation from a model assertion or a generated test log",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def decode(data):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON object field")
        return obj

    def finite(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("non-finite JSON number")
        return number

    try:
        return json.loads(data, object_pairs_hook=unique, parse_float=finite, parse_constant=finite)
    except (RecursionError, UnicodeError) as error:
        raise ValueError("invalid JSON encoding or depth") from error


def relative(value):
    if not isinstance(value, str) or len(value) > 200:
        raise ValueError("invalid artifact path")
    pieces = value.split("/")
    for part in pieces:
        lower = part.lower()
        stem = lower.split(".", 1)[0]
        if (not SEGMENT.fullmatch(part) or lower.startswith(("credential", "secret", "id_rsa", "id_ed25519"))
                or lower.endswith((".pem", ".key", ".p12", ".pfx", ".kdbx"))
                or stem in {"auth", "token", "accounts", "authorized_keys"}):
            raise ValueError("denied artifact path")
    return Path(*pieces)


def dependency_input(name):
    parts = relative(name).parts
    if parts[0] != "dependency":
        return None
    if len(parts) < 3 or not TASK_ID.fullmatch(parts[1]):
        raise ValueError("invalid dependency artifact reference")
    return parts[1], "/".join(parts[2:])


def from_directory(root, name, limit):
    """Reject symlinks along the entire path and special files before opening."""
    path = root
    parts = relative(name).parts
    for index, part in enumerate(parts):
        path = path / part
        st = path.lstat()
        if index < len(parts) - 1:
            if not stat.S_ISDIR(st.st_mode):
                raise ValueError("unsafe artifact directory")
        elif not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > limit:
            raise ValueError("unsafe or oversized artifact file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("artifact exceeds read budget")
    return data


def json_file(path, limit=LIMIT_DOCUMENT):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("JSON document exceeds size limit")
    return decode(data)


def safe_content(raw):
    if SECRET.search(raw):
        raise ValueError("possible credential material")
    text = raw.decode("utf-8")
    if any(ord(ch) < 32 and ch not in "\n\r\t" or 127 <= ord(ch) <= 159 for ch in text):
        raise ValueError("control character in text artifact")
    return text


def public_json(value):
    return safe_content(encode(value))


def validate(name, value):
    def visit(schema, data, where):
        if "$ref" in schema:
            visit(json_file(SCHEMAS / schema["$ref"]), data, where)
            return
        if "enum" in schema and data not in schema["enum"]:
            raise ValueError(f"{where}: unsupported value")
        kind = schema.get("type")
        types = {"object": dict, "array": list, "string": str, "integer": int,
                 "number": (int, float), "null": type(None)}
        if kind and not any(type(data) in (types[t] if isinstance(types[t], tuple) else (types[t],))
                            for t in (kind if isinstance(kind, list) else [kind])):
            raise ValueError(f"{where}: invalid type")
        if isinstance(data, dict):
            fields = schema.get("properties", {})
            extra = schema.get("additionalProperties")
            if (not set(schema.get("required", [])) <= data.keys()
                    or (extra is False and data.keys() - fields.keys())
                    or len(data) > schema.get("maxProperties", 10000)):
                raise ValueError(f"{where}: invalid object fields")
            for key, item in data.items():
                if key in fields:
                    visit(fields[key], item, f"{where}.{key}")
                elif isinstance(extra, dict):
                    if not WORD.fullmatch(key):
                        raise ValueError(f"{where}: invalid metric or parameter name")
                    visit(extra, item, where)
        elif isinstance(data, list):
            if not schema.get("minItems", 0) <= len(data) <= schema.get("maxItems", 10000):
                raise ValueError(f"{where}: invalid item count")
            for index, item in enumerate(data):
                visit(schema["items"], item, f"{where}[{index}]")
        elif isinstance(data, str):
            if (not schema.get("minLength", 0) <= len(data) <= schema.get("maxLength", 10000)
                    or ("pattern" in schema and not re.fullmatch(schema["pattern"], data))
                    or not data.strip()):
                raise ValueError(f"{where}: invalid string")
        elif type(data) in (int, float):
            if (abs(data) > 10**15 or not math.isfinite(data)
                    or not schema.get("minimum", -math.inf) <= data <= schema.get("maximum", math.inf)):
                raise ValueError(f"{where}: invalid numeric range")

    visit(json_file(SCHEMAS / f"{name}.schema.json"), value, name)
    public_json(value)


def distinct(values):
    if len(set(values)) != len(values):
        raise ValueError("duplicate declaration")


def validate_task(task):
    validate("worker-task", task)
    for field in ("dependencies", "tools", "expected_artifacts", "input_artifacts"):
        distinct(task[field])
    for names in (task["input_artifacts"], task["expected_artifacts"]):
        paths = [relative(name).parts for name in names]
        if any(path[:len(other)] == other for path in paths for other in paths if path != other):
            raise ValueError("overlapping artifact paths")
    if task["verifier"] not in VERIFIERS:
        raise ValueError("unauthorized verifier")
    required, parameters, metrics = VERIFIERS[task["verifier"]]
    if set(task["parameters"]) != parameters or (required and task["expected_artifacts"] != [required]):
        raise ValueError("artifacts or parameters differ from registered verifier contract")
    if task["verifier"] == "content-sha256" and (
            set(task["input_artifacts"]) != set(task["expected_artifacts"])
            or len(task["input_artifacts"]) == 0):
        raise ValueError("hash verifier requires explicit reference artifacts")
    if task["verifier"] == "python-jsonl" and "test-vectors.json" not in task["input_artifacts"]:
        raise ValueError("python-jsonl requires a scoped controller test-vectors.json")
    criteria = task["acceptance_criteria"]
    distinct([criterion["metric"] for criterion in criteria])
    if {criterion["metric"] for criterion in criteria} != metrics:
        raise ValueError("acceptance criteria must cover the verifier metrics")
    for criterion in criteria:
        lo, hi = criterion["minimum"], criterion["maximum"]
        if (lo is None and hi is None) or (lo is not None and hi is not None and lo > hi):
            raise ValueError("invalid acceptance threshold")
    distinct(task["retry_policy"]["on"])


def graph(tasks):
    if len(tasks) > 32:
        raise ValueError("task count exceeds limit")
    indexed = {}
    for task in tasks:
        validate_task(task)
        task_id = task["task_id"]
        if task_id in indexed:
            raise ValueError("duplicate task ID")
        indexed[task_id] = task
    waiting = {task_id: set(task["dependencies"]) for task_id, task in indexed.items()}
    if any(deps - indexed.keys() for deps in waiting.values()):
        raise ValueError("unknown dependency")
    for task_id, task in indexed.items():
        for name in task["input_artifacts"]:
            link = dependency_input(name)
            if link and (link[0] not in waiting[task_id] or link[1] not in indexed[link[0]]["expected_artifacts"]):
                raise ValueError("dependency input is outside the producer output contract")
    order = []
    while waiting:
        ready = sorted(task_id for task_id, deps in waiting.items() if not deps)
        if not ready:
            raise ValueError("cyclic task dependencies")
        order.extend(ready)
        for task_id in ready:
            del waiting[task_id]
        for deps in waiting.values():
            deps.difference_update(ready)
    return order


def attempt_bytes(task):
    # Raw streams, controller metadata, trusted test output and materialized artifacts.
    return EXTRA_ATTEMPT_BYTES + task["max_output_bytes"]


def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {"parent_task_id", "budget", "tasks"}:
        raise ValueError("invalid plan fields")
    if not isinstance(plan["parent_task_id"], str) or not TASK_ID.fullmatch(plan["parent_task_id"]):
        raise ValueError("invalid parent task ID")
    budget = plan["budget"]
    if not isinstance(budget, dict) or set(budget) != LIMITS.keys():
        raise ValueError("invalid budget fields")
    for name, value in budget.items():
        if type(value) is not int or not 1 <= value <= LIMITS[name]:
            raise ValueError(f"invalid budget: {name}")
    if budget["max_parallel"] > budget["max_cpu_workers"]:
        raise ValueError("parallelism exceeds CPU budget")
    if not isinstance(plan["tasks"], list) or not plan["tasks"]:
        raise ValueError("plan requires tasks")
    order = graph(plan["tasks"])
    if (len(order) > budget["max_worker_sessions"]
            or sum(map(attempt_bytes, plan["tasks"])) > budget["max_storage_bytes"]):
        raise ValueError("plan exceeds run budget")
    public_json(plan)
    return order


def thresholds(task, metrics):
    return [item["metric"] for item in task["acceptance_criteria"]
            if item["metric"] not in metrics
            or (item["minimum"] is not None and metrics[item["metric"]] < item["minimum"])
            or (item["maximum"] is not None and metrics[item["metric"]] > item["maximum"])]
