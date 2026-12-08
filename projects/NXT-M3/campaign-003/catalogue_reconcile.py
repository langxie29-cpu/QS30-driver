"""R63 deterministic recheck of supplier identity across its global and domestic catalogues."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from catalogue import NEXT, product
from cost_research import HERE, PRIVATE, read

ARCHIVE = PRIVATE / "r63_catalogue"
SKU = re.compile(r"C[0-9]+")


def capture(url, target):
    proc = subprocess.run(
        ["curl", "-fsS", "--proto", "=https", "--connect-timeout", "6", "--max-time", "12",
         "--max-filesize", "2097152", url], capture_output=True, timeout=15)
    if proc.returncode or not proc.stdout:
        return None
    target.write_bytes(proc.stdout)
    return proc.stdout


def review(group):
    code, expected = group["group"], group["restored_mpn"]
    assert SKU.fullmatch(code)
    path = ARCHIVE / (code + ".raw")
    overseas = f"https://www.lcsc.com/product-detail/{code}.html"
    raw = path.read_bytes() if path.exists() else capture(overseas, path)
    result = dict(sku=code, expected_mpn=expected, global_url=overseas,
                  captured_at=datetime.now(timezone.utc).isoformat(), product=None)
    if not raw:
        return result | {"status": "global page unavailable"}
    result.update(global_sha256=hashlib.sha256(raw).hexdigest(), global_bytes=len(raw))
    wrapper = NEXT.search(raw)
    if not wrapper:
        return result | {"status": "global structured data unavailable"}
    catalogue = json.loads(wrapper[1])["props"]["pageProps"].get("webData") or {}
    key, mpn = catalogue.get("productCode"), catalogue.get("productModel")
    pid = catalogue.get("productId")
    if key != code or mpn != expected or type(pid) is not int or pid <= 0:
        return result | {"status": "global SKU, MPN or exact product identifier mismatch"}
    url = f"https://item.szlcsc.com/{pid}.html"
    product_path = ARCHIVE / f"{code}.domestic.raw"
    domestic = product_path.read_bytes() if product_path.exists() else capture(url, product_path)
    result.update(domestic_url=url)
    if not domestic:
        return result | {"status": "domestic product page unavailable"}
    result.update(domestic_sha256=hashlib.sha256(domestic).hexdigest(), domestic_bytes=len(domestic))
    note = product(url, domestic)
    if not note or (note["sku"], note["mpn"]) != (code, expected):
        return result | {"status": "domestic cross-reference product identity unconfirmed"}
    return result | {"product": note, "status": "cross-catalogue product identity verified; domestic tier open"}


def main():
    ARCHIVE.mkdir(mode=0o700, exist_ok=True)
    top = [row["name"] for row in read(HERE / "COST_PARETO.csv")
           if row["level"] == "purchase_group" and int(row["rank"]) <= 20 and SKU.fullmatch(row["name"])]
    focus = set(top) | {"C2077706", "C844248"}
    groups = {row["group"]: row for row in read(PRIVATE / "R45_PURCHASE_GROUPS.csv")
              if row["modules"] == "3" and row["group"] in focus}
    assert groups.keys() == focus
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(review, (groups[group] for group in sorted(groups))))
    (HERE / "R63_CATALOGUE_RECONCILIATION.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
