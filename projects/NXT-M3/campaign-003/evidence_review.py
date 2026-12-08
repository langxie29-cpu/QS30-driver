"""Export privately audited Worker evidence, keeping raw pages and billing rows local."""
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

from catalogue import product
from cost_research import HERE, PRIVATE, dump, read

WORK = PRIVATE / "evidence/worker"
MONEY = D(".01")


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def review():
    purchase = [row for row in read(PRIVATE / "R45_PURCHASE_GROUPS.csv") if row["modules"] == "3"]
    index = {(row["scenario"], row["restored_mpn"]): row for row in purchase if row["restored_mpn"]}
    offers, sources, sessions = {}, [], []
    for folder in WORK.iterdir():
        if not (folder / "summary.json").exists():
            continue
        summary = json.loads((folder / "summary.json").read_text())
        sessions.append((folder, summary))
        for source in records(folder / "sources.jsonl"):
            if source["status"] != "PUBLIC_SOURCE":
                continue
            file = folder / source["path"]
            raw = file.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == source["sha256"]
            link = source["location"]
            assert urlsplit(link).scheme == "https" and not urlsplit(link).query
            note = "archived source, claim review required"
            if "/404" in link or "/cross-reference/" in link:
                note = "not an exact purchasing product page"
            row = {key: source[key] for key in ("id", "sha256", "captured_at")}
            sources.append(dict(**row, task=folder.name, url=link, scope=note))
            part = product(link, raw)
            if part and (part["currency"] == "CNY"
                         and any(mpn == part["mpn"] for _, mpn in index.keys())):
                assert part["published_unit_price"] is not None
                key = (part["mpn"], part["sku"])
                if key not in offers or row["captured_at"] > offers[key]["captured_at"]:
                    offers[key] = dict(part, **row, source=link, harvested_from=folder.name)

    catalogue_path = HERE / "R63_CATALOGUE_RECONCILIATION.json"
    if catalogue_path.exists():
        for evidence in json.loads(catalogue_path.read_text()):
            part = evidence["product"]
            if part and part["currency"] == "CNY" and part["published_unit_price"] is not None:
                key = (part["mpn"], part["sku"])
                offers.setdefault(key, dict(part, sha256=evidence["domestic_sha256"],
                                             captured_at=evidence["captured_at"], id=evidence["sku"],
                                             source=evidence["domestic_url"], harvested_from="R63 local catalogue check"))

    procurement, scenarios = [], []
    for info in sorted(offers.values(), key=lambda row: row["mpn"]):
        for label in ("R14.7_headless", "A_minimum_ECO"):
            group = index.get((label, info["mpn"]))
            if group is None:
                continue
            qty = int(group["installed_qty"])
            d = D(str(info["published_unit_price"]))
            procurement.append(dict(info, scenario=label, basket=group["basket"], installed_qty_nine=qty,
                                    old_installed_cny=group["installed"], observed_price_times_qty=(d * qty).quantize(MONEY),
                                    tier_qty="", purchase_multiple="", package_count="", confirmed_cash="",
                                    qualification="public structured catalogue, tier and checkout unverified",
                                    tax="UNKNOWN", shipping="UNKNOWN"))
    known_issues = {
        "MSS1278-223MLD": "Coilcraft exact identity confirmed in R14.7; domestic channel result remains candidate",
        "ESP32-S3-WROOM-1-N8": "stock and price for exact N8 variant not qualified",
        "GZC13-F": "socket and 13-pin mechanics need exact product evidence and fit",
        "QS30-1": "owner stock zero incremental; replacement purchase for nine requires a fresh exact quote",
        "130 × 80 mm four-layer PCB": "configured China quote by exact dimensions and layers open",
        "Module enclosure": "three touch-safe module enclosures require priced design and assembly",
        "External power": "qualified power adapters, cable loss and logistics pending",
    }
    procurement.extend({"mpn": name, "qualification": status, "confirmed_cash": ""}
                       for name, status in known_issues.items())
    dump(HERE / "PROCUREMENT_LEDGER.csv", procurement)

    for base in read(HERE / "COST_COMPARISON.csv"):
        if base["modules"] != "3" or base["basket"] != "C" or not base["known_installed"]:
            continue
        label = base["scenario"]
        delta = sum((D(row["observed_price_times_qty"]) - D(row["old_installed_cny"])
                     for row in procurement if row.get("scenario") == label and row["old_installed_cny"]
                     and (row["warehouse_stock"] or 0) >= row["installed_qty_nine"]), D(0))
        scenarios.append(dict(scenario=label, scope="9 digits Basket C scenario only", domestic_eligible_checkout="",
                              delta_cny=delta, anchor_known_cny=base["known_installed"],
                              sensitivity_known_cny=D(base["known_installed"]) + delta,
                              sensitivity_material_low_cny=D(base["planned_installed_low"]) + delta,
                              sensitivity_material_high_cny=D(base["planned_installed_high"]) + delta,
                              interpretation="catalogue scalar times fitted quantity; explicit tiers unverified"))
    dump(HERE / "R52_DOMESTIC_SENSITIVITY.csv", scenarios)

    # Use session boundaries from the single serialized archive and provider settlements.
    rows = records(WORK / "budget.jsonl")
    batches = []
    for event in rows:
        if event["kind"] == "session":
            batches.append([event])
        else:
            batches[-1].append(event)
    ordered_sessions = sorted(sessions, key=lambda v: (v[0] / "start.json").stat().st_mtime_ns)
    assert len(ordered_sessions) == len(batches)
    usage = []
    for (folder, summary), events in zip(ordered_sessions, batches, strict=True):
        linked = {event["ticket"]: event.get("usage") for event in events if event["kind"] == "settle"}
        requests = [ev for ev in events if ev["kind"] == "model"]
        measured = [val for val in linked.values() if val is not None]
        miss = sum((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) for u in measured)
        hit = sum(u.get("cache_read_input_tokens") or 0 for u in measured)
        output = sum(u.get("output_tokens") or 0 for u in measured)
        held_in = sum(req["input"] for req in requests if not linked.get(req["ticket"]))
        held_out = sum(req["output"] for req in requests if not linked.get(req["ticket"]))
        searches = sum(ev["kind"] == "search" for ev in events)
        attempts = sorted(folder.glob("submission-*.validation.json"))
        def passes(path):
            return not json.loads(path.read_text())["issues"]

        usage.append(dict(session=folder.name, generation_requests=len(requests), usage_known=len(measured),
                          input_tokens=miss + hit, cache_hit_tokens=hit, output_tokens=output,
                          held_input_tokens=held_in, held_output_tokens=held_out,
                          search_requests_reserved=searches, worker_tools=sum(ev["kind"] == "tool" for ev in events),
                          first_protocol_submission_pass=bool(attempts and passes(attempts[0])),
                          final_protocol_submission_pass=summary["submitted"],
                          recovered_final_json=(folder / "final.recovered.json").exists(),
                          resubmissions=max(0, len(attempts) - 1), elapsed_s=summary["elapsed_s"],
                          model_fee_peak_cny_est=(2 * miss + D(".04") * hit + 8 * output) / 1_000_000,
                          search_fee_cny_upper=D(".005") * searches,
                          unknown_fee_cny_upper=D(2 * held_in + 8 * held_out) / 1_000_000,
                          upstream_reason=summary["final_reason"].get("kind"),
                          budget_state="local balance checked; exact spend dependent on invoice"))
    dump(HERE / "MODEL_USAGE.csv", usage)

    path = HERE / "SOURCE_MANIFEST.json"
    manifest = json.loads(path.read_text())
    manifest["worker_public_sources"] = sorted(sources, key=lambda row: (row["task"], row["id"]))
    manifest["technical_reference_urls"] = [
        "https://www.ti.com/product/SN74HC595",
        "https://www.st.com/en/interfaces-and-transceivers/uln2803a.html",
        "https://jlcpcb.com/help/article/pcb-assembly-price",
        "https://jlcpcb.com/help/article/pcb-assembly-faqs",
        "https://api-docs.deepseek.com/zh-cn/quick_start/pricing/",
        "https://api-docs.deepseek.com/guides/kv_cache/",
    ]
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    review()
