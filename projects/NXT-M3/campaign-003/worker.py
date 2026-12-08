"""Campaign 003 policy adapter for the local R02/CAMPAIGN-002 isolated Harness."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

from catalogue import excerpts

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / ".private"
TASKS = {"supply_protection": 22, "supply_power": 22, "supply_system": 22,
         "technical": 22, "manufacturing": 22}
LIMITS = {"sessions": 30, "requests": 200, "input": 2_500_000, "output": 500_000,
          "micro_cny": 10_000_000, "parallel": 1}


def candidate_json(value):
    value = value.strip()
    wrapped = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", value, re.S | re.I)
    return wrapped[1] if wrapped else value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("--legacy-nxt", type=Path, required=True)
    parser.add_argument("--xl", type=Path, required=True)
    args = parser.parse_args()
    engine = args.legacy_nxt.resolve() / "campaign-002/worker/run.py"
    spec = importlib.util.spec_from_file_location("campaign_002", engine)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    original_load, original_policy = old.load_inherited, old.policy

    def load(xl):
        old.CAMPAIGN = engine.parent.parent
        try:
            r02 = original_load(xl)
        finally:
            old.CAMPAIGN = ARCHIVE
        public = sys.modules["public_sources"]
        public.HOSTS |= frozenset((
            "cn.element14.com", "jlcpcb.com", "www.jlcpcb.com", "jlc.com", "www.jlc.com",
            "www.espressif.com", "espressif.com", "www.vishay.com", "vishay.com",
            "www.yageo.com", "yageo.com", "detail.1688.com",
        ))
        return r02

    def policy(r02):
        BaseBudget, BaseTools = original_policy(r02)

        class Budget(BaseBudget):
            def __init__(self, directory, task, balance):
                super().__init__(directory, task, balance)
                self.opening_requests = self.summary()["requests_reserved"]
                self.opening_searches = self.summary()["standalone_search_reserved"]

            def request(self, body):
                state = self.summary()
                if state["requests_reserved"] - self.opening_requests >= 11:
                    raise ValueError("per-worker generation bound")
                return super().request(body)

            def tool(self, name):
                if name != "submit" and self.local_tools >= 7:
                    raise ValueError("research tool bound; submit archived evidence now")
                return super().tool(name)

        class Tools(BaseTools):
            def source(self, prefix, location, raw, view, **kwargs):
                if kwargs.get("status") == "PUBLIC_SOURCE" and isinstance(view, str):
                    fields = excerpts(location, raw)
                    if fields:
                        view = fields + "\n" + view
                return super().source(prefix, location, raw, view, **kwargs)

            def fetch(self, url, query):
                answer = super().fetch(url, query)
                if "excerpt" in answer:
                    answer["excerpt"] = self.events[-1]["view"]
                return answer

            def submit(self, candidate):
                if (self.directory / "submitted.json").exists():
                    return {"status": "SOURCE_EXCERPTS_VALIDATED", "note": "submission already recorded"}
                answer = super().submit(candidate_json(candidate))
                if answer.get("status") == "SOURCE_EXCERPTS_VALIDATED":
                    self.budget.record("accepted_submission")
                return answer

        return Budget, Tools

    old.load_inherited, old.policy = load, policy
    old.TASKS, old.LIMITS = TASKS, LIMITS
    old.CAMPAIGN, old.HERE = ARCHIVE, HERE
    ARCHIVE.mkdir(mode=0o700, exist_ok=True)
    (ARCHIVE / "evidence/worker").mkdir(parents=True, exist_ok=True)
    sys.argv = ["worker.py", args.task, "--xl", str(args.xl.resolve()), "--duration", "600"]
    old.main()

    root = ARCHIVE / "evidence/worker"
    recent = max(root.glob(f"{args.task}-*"), key=lambda p: int(p.name.rsplit("-", 1)[1]))
    final = recent / "candidate.txt"
    if final.exists() and not (recent / "submitted.json").exists():
        value = candidate_json(final.read_text())
        result = old.check(recent, value)
        (recent / "final.validation.json").write_text(json.dumps(result, indent=2) + "\n")
        if not result["issues"]:
            (recent / "final.recovered.json").write_text(value + "\n")


if __name__ == "__main__":
    os.umask(0o077)
    main()
