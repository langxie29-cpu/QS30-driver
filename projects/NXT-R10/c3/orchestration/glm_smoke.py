"""Run both GLM models through the existing Messages transport and C3 sandbox."""
from decimal import Decimal
import hashlib
import http.client
import json
from uuid import uuid4

from dispatch import (
    GLM_HOST, GLM_MODELS, GLM_PATH, ROOT, STATE, atomic_json, db,
    glm_credential, json_text, request_messages, safe_content, shell,
)

MAX_OUTPUT = 2048
INPUT_ALLOWANCE = 8704  # 8192 wire bytes plus provider framing allowance
BUDGET_MICROYUAN = 1_000_000
MAX_CALLS = 6
TOOL = {
    "name": "read_startup_result",
    "description": "Read the existing C3 startup short circuit evidence through the local sandbox.",
    "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
}
PRICING = "https://docs.bigmodel.cn/cn/guide/start/pricing"


def reserve(model, raw):
    input_rate, output_rate = GLM_MODELS[model]
    allowance = (INPUT_ALLOWANCE * input_rate + MAX_OUTPUT * output_rate + 999999) // 1_000_000
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("""CREATE TABLE IF NOT EXISTS campaign006_glm_smoke (
            id INTEGER PRIMARY KEY, model TEXT NOT NULL, request_sha256 TEXT NOT NULL,
            reserved_microyuan INTEGER NOT NULL, status INTEGER, usage TEXT, response_model TEXT
        )""")
        count, total = con.execute(
            "SELECT count(*), COALESCE(sum(reserved_microyuan),0) FROM campaign006_glm_smoke"
        ).fetchone()
        if count >= MAX_CALLS or total + allowance > BUDGET_MICROYUAN:
            raise ValueError("Initial GLM test budget exhausted")
        return con.execute(
            "INSERT INTO campaign006_glm_smoke(model,request_sha256,reserved_microyuan) VALUES (?,?,?)",
            (model, hashlib.sha256(raw).hexdigest(), allowance)).lastrowid


def invoke(model, key, messages):
    data = {"model": model, "max_tokens": MAX_OUTPUT, "messages": messages, "tools": [TOOL]}
    # GLM-5.4 requires thinking. Keep the provider default and return its full
    # assistant content alongside the tool result.
    if model == "glm-5.3-flash":
        data["thinking"] = {"type": "disabled"}
    raw = json_text(data).encode()
    safe_content(raw)
    if len(raw) > 8192:
        raise ValueError("GLM interface test input cap exceeded")
    ticket = reserve(model, raw)
    status, answer, usage = None, {}, None
    try:
        status, answer = request_messages(GLM_HOST, GLM_PATH, key, raw)
        if not isinstance(answer, dict):
            answer = {}
        raw_usage = answer.get("usage")
        usage = {k: v for k, v in raw_usage.items() if k in (
            "input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"
        ) and type(v) is int and v >= 0} if isinstance(raw_usage, dict) else None
        if status != 200:
            raise ValueError(f"GLM HTTP {status}")
        if answer.get("model") != model or not isinstance(answer.get("content"), list):
            raise ValueError("Unexpected model or Messages response format")
        return answer["content"]
    finally:
        response_model = answer.get("model")
        with db() as con:
            con.execute(
                "UPDATE campaign006_glm_smoke SET status=?,usage=?,response_model=? WHERE id=?",
                (status, json.dumps(usage), response_model if response_model in GLM_MODELS else None,
                 ticket))


def run_model(model, key, evidence, expected):
    messages = [{"role": "user", "content": (
        "Call read_startup_result exactly once with {} before answering. The tool reads a real "
        "test result. After it returns, reply only with valid JSON using exactly verdict, "
        "window_ms, physical. Copy those three fields from the tool result. No markdown."
    )}]
    content = invoke(model, key, messages)
    calls = [part for part in content if part.get("type") == "tool_use"]
    if len(calls) != 1 or calls[0].get("name") != TOOL["name"] or calls[0].get("input") != {}:
        raise ValueError("Model did not make the declared native tool call")
    messages.extend([{"role": "assistant", "content": content},
                     {"role": "user", "content": [{
                         "type": "tool_result", "tool_use_id": calls[0]["id"], "content": evidence
                     }]}])
    answer = invoke(model, key, messages)
    if any(part.get("type") == "tool_use" for part in answer):
        raise ValueError("Unexpected second tool request")
    reply = json.loads("".join(part["text"] for part in answer if part.get("type") == "text"))
    if reply != expected:
        raise ValueError("Structured reply differs from local C3 acceptance data")
    return reply


def smoke_test():
    output = ROOT / "c3/evidence/GLM_SMOKE.json"
    local_report = STATE / "glm-smoke.json"
    cached = json.loads(local_report.read_text()) if local_report.exists() else {}
    models = cached.get("models", {})
    if all(models.get(model, {}).get("status") == "PASS" for model in GLM_MODELS):
        if not output.exists() or json.loads(output.read_text()) != cached:
            atomic_json(output, cached)
        print(json_text(cached), end="")
        return 0
    source = shell(STATE / "POWER/work", {"command": (
        "cat c3/power/evidence/startup_pre_short.json"
    ), "timeout": 15})
    if source["exit"] != 0:
        raise SystemExit("C3 sandbox evidence read failed before any GLM request")
    evidence = json.loads(source["stdout"])
    expected = {name: evidence[name] for name in ("verdict", "window_ms", "physical")}
    key = glm_credential()
    for model in GLM_MODELS:
        if models.get(model, {}).get("status") == "PASS":
            continue
        try:
            verdict = run_model(model, key, json_text(expected), expected)
        except (ValueError, OSError, http.client.HTTPException) as error:
            models[model] = {"status": "FAIL", "reason": str(error) if type(error) is ValueError else type(error).__name__}
        else:
            models[model] = {"status": "PASS", "native_tool_round_trip": True, "structured_result": verdict}

    with db() as con:
        rows = con.execute(
            "SELECT model,status,response_model,usage,reserved_microyuan FROM campaign006_glm_smoke ORDER BY id"
        ).fetchall()
    estimated = Decimal(0)
    for model, _, _, usage, _ in rows:
        tokens = json.loads(usage or "null") or {}
        input_rate, output_rate = GLM_MODELS[model]
        estimated += ((tokens.get("input_tokens", 0) + tokens.get("cache_read_input_tokens", 0)
                       + tokens.get("cache_creation_input_tokens", 0)) * input_rate
                      + tokens.get("output_tokens", 0) * output_rate) / Decimal(10**12)
    report = {"endpoint": f"https://{GLM_HOST}{GLM_PATH}", "pricing": PRICING,
              "budget_cny": "1", "reserved_cny": str(Decimal(sum(row[4] for row in rows)) / 10**6),
              "estimated_usage_cny": str(estimated), "sandbox_evidence_exit": source["exit"],
              "models": models, "requests": [{"model": model, "http": status, "response_model": response_model,
                                             "usage": json.loads(usage or "null")}
                                            for model, status, response_model, usage, _ in rows],
              "scope": "Interface verification using existing C3 evidence. No paid engineering run."}
    atomic_json(local_report, report)
    atomic_json(output, report)
    print(json_text(report), end="")
    return int(any(item["status"] != "PASS" for item in models.values()))
