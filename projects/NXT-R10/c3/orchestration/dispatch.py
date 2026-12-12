"""Resume C3 DeepSeek jobs using XL-001's SQLite and isolated tool executor."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

XL = Path(os.environ.get("XL_ROOT", Path.home() / "Documents/Codex/2026-12-06-linux-agent/xl"))
sys.path.insert(0, str(XL / "bin"))
from xl_orc_provider import configured_credential
from xl_orc_protocol import safe_content
from xl_orc_sandbox import mounts, run, tool_mount

ROOT = Path(__file__).resolve().parents[2]
DB = XL / "state/tasks.sqlite3"
STATE = XL / "artifacts/orchestration/CAMPAIGN-006"
FOOTPRINTS = Path(os.environ.get("C3_KICAD_FOOTPRINTS", STATE / "kicad/usr/share/kicad/footprints"))
BASE = "aabdca7e6e39036c62648f9234c6b82baf2837d6"
MODEL = "deepseek-flash"
GLM_MODELS = {"glm-5.3-flash": (800_000, 2_800_000), "glm-5.4": (8_000_000, 28_000_000)}
GLM_HOST = "open.bigmodel.cn"
GLM_PATH = "/api/anthropic/v1/messages"
USAGE_CEILING = 35
OUTPUT_LIMIT = 5800
TOOL_TEXT_MAX = 11500
SOURCE_HOSTS = ("ti.com", "onsemi.com", "diodes.com", "espressif.com", "nexperia.com", "st.com",
                "omron.com", "jst-mfg.com", "szlcsc.com", "lcsc.com", "jlc.com", "jlcpcb.com",
                "kicad.org", "mouser.cn", "digikey.com", "vishay.com", "bourns.com", "github.com",
                "raw.githubusercontent.com", "duckduckgo.com", "bing.com", "www.google.com")

def db():
    return sqlite3.connect(DB, timeout=30)

def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"

def atomic_json(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json_text(data))
    temp.replace(path)

def load(path):
    return json.loads(path.read_text())

def init(tasks):
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS campaign006_tasks (
            id TEXT PRIMARY KEY, dependencies TEXT NOT NULL, worker TEXT NOT NULL,
            baseline TEXT NOT NULL, state TEXT NOT NULL, task TEXT NOT NULL,
            attempt INTEGER NOT NULL DEFAULT 0, result TEXT, evidence TEXT, next_action TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS campaign006_decisions (
            id TEXT PRIMARY KEY, task_id TEXT NOT NULL, status TEXT NOT NULL, evidence TEXT,
            decision TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS campaign006_model (
            id INTEGER PRIMARY KEY, job TEXT NOT NULL, input_sha256 TEXT NOT NULL, state TEXT NOT NULL,
            output_limit INTEGER NOT NULL, http INTEGER, usage TEXT, evidence TEXT);
        """)
        for task, spec in tasks.items():
            con.execute("""INSERT OR IGNORE INTO campaign006_tasks
                           (id,dependencies,worker,baseline,state,task) VALUES (?,?,?,?,'QUEUED',?)""",
                        (task, json_text(spec.get("dependencies", [])), MODEL, BASE, json_text(spec)))
        for item in load(STATE / "decisions.json"):
            con.execute("""INSERT OR IGNORE INTO campaign006_decisions(id,task_id,status,evidence,decision)
                           VALUES (?,?,?,?,?)""",
                        (item["id"], item["task"], item["status"], item["evidence"], item["decision"]))

def transition(task, status, result=None, next_action=None, retry=False):
    with db() as con:
        con.execute("""UPDATE campaign006_tasks SET state=?, result=COALESCE(?,result), evidence=?,
                       next_action=?, attempt=attempt+?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                    (status, result, str(STATE / task), next_action, int(retry), task))

def reserve(job, raw):
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT count(*) FROM campaign006_model").fetchone()[0] >= USAGE_CEILING:
            raise ValueError("Existing request ceiling reached")
        return con.execute(
            "INSERT INTO campaign006_model(job,input_sha256,state,output_limit) VALUES (?,?,'RUNNING',?)",
            (job, hashlib.sha256(raw).hexdigest(), OUTPUT_LIMIT)).lastrowid

def settle(ticket, status, usage, path, accepted):
    with db() as con:
        con.execute("UPDATE campaign006_model SET state=?,http=?,usage=?,evidence=? WHERE id=?",
                    ("DELIVERED" if accepted else "FAILED", status, json_text(usage), str(path), ticket))

TOOLS = [
    {"name":"shell","description":"Execute one shell command inside your isolated writable checkout. Python, KiCad CLI, ngspice, Git, SQLite, PDF tools. Read current files, modify and verify. Return output limits and exit status.",
     "input_schema":{"type":"object","properties":{"command":{"type":"string"},"timeout":{"type":"integer"}},"required":["command"]}},
    {"name":"web","description":"Search the public web (query) or fetch a public manufacturer/supplier URL. PDF downloads are retained in working copy and parsed with pdftotext. Do not use query and URL together.",
     "input_schema":{"type":"object","properties":{"query":{"type":"string"},"url":{"type":"string"},"page":{"type":"integer"}}}},
]

def request_messages(host, path, key, raw):
    with closing(http.client.HTTPSConnection(host, timeout=120)) as conn:
        conn.request("POST", path, body=raw, headers={
            "Content-Type":"application/json","Accept":"application/json",
            "x-api-key":key,"anthropic-version":"2023-06-01"})
        response = conn.getresponse()
        payload = response.read(1048577)
    if len(payload) > 1048576 or key.encode() in payload:
        raise ValueError("Provider response exceeds limits or contains a credential")
    try:
        return response.status, json.loads(payload)
    except ValueError:
        return response.status, {}

def glm_credential():
    path = Path.home() / ".config/xl/glm.key"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("GLM credential must be an owner-only regular file")
        raw = stream.read(513).strip()
    if not re.fullmatch(rb"[a-zA-Z0-9._-]{16,512}", raw):
        raise ValueError("Invalid GLM credential format")
    return raw.decode("ascii")

def provider(job, key, messages, out):
    system = (
        "You are the DeepSeek engineering executor of a real NXT-R10 project. Use native tools NOW; "
        "do real verifiable work in /work, with sources and tests. Start with a single tool call containing "
        "all obvious independent shell actions, then read the returned output and repair. Each task has a "
        "hard API turn limit, so execute edits and validation early. File edits and tool commands only "
        "inside authorized paths. No purchasing, manufacturing, external messages, remote pushes, hardware "
        "interaction, secrets, changes to acceptance criteria, or electric safety release. "
        "Use the file ownership in the request. Provisional status is honest. Final response use a short "
        "Chinese status with PASS or BLOCKED and paths/tests. Prefer tool output over prior generated text."
    )
    raw = json_text({"model":MODEL,"system":system,"temperature":0.2,"max_tokens":OUTPUT_LIMIT,
                     "thinking":{"type":"disabled"},"tools":TOOLS,"messages":messages}).encode()
    safe_content(raw)
    if len(raw)>95000:
        raise ValueError("Scoped request byte cap exceeded")
    ticket = reserve(job, raw)
    status = None
    answer = {}
    path = out / f"request-{ticket}.json"
    try:
        status, answer = request_messages("api.deepseek.com", "/anthropic/v1/messages", key, raw)
        atomic_json(path, answer)
        if status != 200 or not isinstance(answer.get("content"),list):
            raise ValueError(f"DeepSeek HTTP {status}: {answer.get('error',{}).get('type','response')}")
        return answer
    finally:
        settle(ticket, status, answer.get("usage"), path, status==200 and "content" in answer)

def permitted_url(url):
    parsed = urlparse(url)
    name = parsed.hostname or ""
    if (parsed.scheme!="https" or parsed.username or parsed.password or parsed.port not in (None,443)
            or not any(name==domain or name.endswith("."+domain) for domain in SOURCE_HOSTS)):
        raise ValueError("Only approved public HTTPS engineering sources are available")
    return url

class ScopedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, permitted_url(newurl))

def fetch(root, args):
    query, url = args.get("query"), args.get("url")
    if bool(url)==bool(query):
        raise ValueError("Supply exactly one query or URL")
    if query and (not isinstance(query,str) or len(query)>240):
        raise ValueError("Search query cap")
    if query:
        url = "https://www.google.com/search?" + urlencode({"q":query,"num":8})
    path = root.parent / "web"
    path.mkdir(exist_ok=True)
    name = hashlib.sha256(url.encode()).hexdigest()[:18]
    opener = build_opener(ScopedRedirect)
    with opener.open(Request(permitted_url(url), headers={"User-Agent":"Mozilla/5.0"}), timeout=12) as res:
        raw = res.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:
        raise ValueError("Source byte cap")
    if raw.startswith(b"%PDF"):
        pdf = path / (name+".pdf")
        pdf.write_bytes(raw)
        page = args.get("page")
        flags = ["-f",str(page),"-l",str(page)] if type(page) is int and 1<=page<=1000 else []
        proc = subprocess.run(["pdftotext","-layout",*flags,str(pdf),"-"], timeout=10, capture_output=True)
        text = proc.stdout.decode(errors="replace")
        if not flags:
            (path/(name+".txt")).write_text(text)
    else:
        (path/(name+".html")).write_bytes(raw)
        html=raw.decode(errors="replace")
        links=re.findall(r'https?[^"<>\s]+',html)
        text="\n".join(dict.fromkeys(link for link in links if len(link)<350))[:8000] if query else re.sub(r"<[^>]*>"," ",re.sub(r"<(script|style)\b[^>]*>.*?</\1>","",html,flags=re.S|re.I))
    return {"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"stored":"/web/"+name,"text":text[:TOOL_TEXT_MAX]}

def shell(root, args):
    command = args.get("command")
    if not isinstance(command,str) or not 1 <= len(command) <= 28000:
        raise ValueError("Shell command size out of scope")
    bound=int(args.get("timeout",45))
    if not 1 <= bound <= 110:
        raise ValueError("Shell timeout of 1–110 s required")
    kpaths = ["--ro-bind",str(FOOTPRINTS),"/footprints"] if FOOTPRINTS.is_dir() else []
    imports = ["--setenv","PATH","/labtools/bin:/usr/bin:/bin","--setenv","GIT_CONFIG_NOSYSTEM","1",
               "--setenv","KICAD9_FOOTPRINT_DIR","/footprints",
               "--setenv","PYTHONPATH","/labtools/lib/python3/dist-packages",
               "--ro-bind",str(STATE/"source"),"/sources"]
    worker_web = root.parent / "web"
    worker_web.mkdir(exist_ok=True)
    cmd=[*mounts(cwd="/work"),*tool_mount(),"--bind",str(root),"/work",*imports,*kpaths,
         "--ro-bind",str(worker_web),"/web",
         "--","/usr/bin/bash","-c",command]
    result=run("xl-c3-"+uuid4().hex[:14],cmd,bound,sorted(os.sched_getaffinity(0))[:2])
    return {"status":result.status,"exit":result.returncode,"seconds":result.elapsed_seconds,
            "stdout":result.stdout.decode(errors="replace")[-TOOL_TEXT_MAX:],
            "stderr":result.stderr.decode(errors="replace")[-min(3000,TOOL_TEXT_MAX):]}

def call_tool(root, content):
    try:
        action={"shell":shell,"web":fetch}[content["name"]]
        return action(root,content["input"])
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return {"error":str(error)[:350]}

def checkout(job, spec):
    directory=STATE/job
    directory.mkdir(exist_ok=True, mode=0o700)
    root=directory/"work"
    if not root.exists():
        shutil.copytree(STATE/"seed",root)
        subprocess.run(["git","init","-q",root],check=True)
        subprocess.run(["git","-C",root,"add","."],check=True)
        subprocess.run(["git","-C",root,"-c","user.name=x.l","-c","user.email=xl@lab.invalid",
                        "commit","-qm","Campaign 006 isolated input snapshot"],check=True)
    return directory,root

def worker(job, spec, key):
    out,root=checkout(job,spec)
    progress=out/"transcript.json"
    history=load(progress) if progress.exists() else {
        "turn":0,"messages":[{"role":"user","content":json_text({
            "job":job,"spec":spec,"decisions":[d for d in load(STATE/"decisions.json") if d["task"] in (job,"ALL")],
            "workspace":"R10 source at repo root. Existing candidates in worker-seeds/ and originals in c2/, PDFs and raw pages in /sources. Authorized ownership in spec.",
            "required":"Start with shell/source tools; produce executable work then verify. Use git status and checks. Existing seeds are drafts and may have errors. Do not rewrite unrelated files."
        })}]}
    messages=history["messages"]
    transition(job,"RUNNING",retry=history["turn"]>0)
    try:
        while history["turn"]<spec["turns"]:
            # Durable replay prevents another model request after host interruption.
            pending=history.get("pending")
            if pending is None:
                pending=provider(job,key,messages,out)
                history["turn"]+=1
                history["pending"]=pending
                atomic_json(progress,history)
            content=pending["content"]
            requests=[part for part in content if part.get("type")=="tool_use"]
            if not requests:
                final="\n".join(part.get("text","") for part in content if part.get("type")=="text")
                (out/"result.md").write_text(final+"\n")
                history.pop("pending",None)
                atomic_json(progress,history)
                break
            responses=[]
            for index,part in enumerate(requests[:8]):
                record=out/f"tool-{history['turn']}-{index}.json"
                if record.exists():
                    value=load(record)["output"]
                else:
                    value=call_tool(root,part)
                    atomic_json(record,{"call":part,"output":value})
                responses.append({"type":"tool_result","tool_use_id":part["id"],
                                  "content":json_text(value)[:TOOL_TEXT_MAX]})
            for part in requests[8:]:
                responses.append({"type":"tool_result","tool_use_id":part["id"],"content":"Tool call per-turn cap"})
            messages.extend(({"role":"assistant","content":content},{"role":"user","content":responses}))
            history.pop("pending",None)
            atomic_json(progress,history)
        transition(job,"VERIFYING",next_action="Deterministic acceptance")
        validation=shell(root,{"command":spec["verify"],"timeout":100})
        atomic_json(out/"acceptance.json",validation)
        result="PASS" if validation.get("exit")==0 else "FAILED"
        transition(job,result,f"Verifier exit {validation.get('exit')}","Integrate verified paths" if result=="PASS" else "Repair queue or engineering decision")
        return job,result
    except (ValueError,OSError,http.client.HTTPException) as error:
        transition(job,"FAILED",str(error),"Resume from latest transcript after diagnosis")
        return job,str(error)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,choices=range(1,7),default=6)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preflight",action="store_true",help="Verify shell, Git, SQLite, and EDA tools without billing")
    mode.add_argument("--glm-smoke",action="store_true",help="Use the separate, bounded GLM interface-test allowance")
    args=parser.parse_args()
    tasks=load(STATE/"tasks.json")
    init(tasks)
    daemon=STATE/"dispatch.lock"
    from fcntl import flock, LOCK_EX, LOCK_NB
    with daemon.open("a") as lock:
        flock(lock,LOCK_EX|LOCK_NB)
        if args.glm_smoke:
            from glm_smoke import smoke_test
            return smoke_test()
        _, root = checkout("POWER", tasks["POWER"])
        smoke = shell(root, {"command": "set -e; test -r tools/design.py; git rev-parse --is-inside-work-tree; sqlite3 :memory: 'select 1'; python3 --version; ngspice --version; kicad-cli version; test -r /sources/TPS2660.pdf; test -d /footprints", "timeout":25})
        atomic_json(STATE/"preflight.json",smoke)
        if smoke.get("exit") != 0:
            raise SystemExit("Isolated tool preflight failed. See preflight.json.")
        if args.preflight:
            print(json_text(smoke),end="")
            return
        with db() as con:
            exhausted = con.execute("SELECT count(*) FROM campaign006_model").fetchone()[0] >= USAGE_CEILING
            if exhausted:
                con.executemany("""UPDATE campaign006_tasks SET state='BLOCKED',
                                   next_action='Existing DeepSeek request ceiling exhausted; retain evidence and resume after owner authorization',
                                   updated_at=CURRENT_TIMESTAMP WHERE id=? AND state != 'PASS'""",
                                ((job,) for job in tasks))
        if exhausted:
            raise SystemExit("Existing DeepSeek request ceiling reached")
        credential=configured_credential()
        with db() as con:
            states=dict(con.execute("SELECT id,state FROM campaign006_tasks"))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            while True:
                ready={i:s for i,s in tasks.items() if states.get(i) in ("QUEUED","READY","RETRY","RUNNING")
                       and all(states.get(a)=="PASS" for a in s.get("dependencies",[]))}
                if not ready:
                    break
                for i in ready:
                    transition(i,"READY")
                futures=[pool.submit(worker,i,s,credential) for i,s in ready.items()]
                for future in futures:
                    print(*future.result(),flush=True)
                with db() as con:
                    states=dict(con.execute("SELECT id,state FROM campaign006_tasks"))

if __name__=="__main__":
    raise SystemExit(main())
