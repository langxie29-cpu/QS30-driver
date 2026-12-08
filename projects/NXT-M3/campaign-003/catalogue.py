"""Extract explicitly published product metadata from an archived product detail page."""
import json
import re
from urllib.parse import urlsplit

ITEM = "item.szlcsc.com"
NEXT = re.compile(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
LINKED = re.compile(rb'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', re.S)


def product(url, raw):
    if urlsplit(url).hostname != ITEM:
        return None
    pages = NEXT.search(raw)
    if not pages:
        return None
    data = json.loads(pages[1])["props"]["pageProps"]
    native = data.get("webData", {}).get("productRecord", {})
    for match in LINKED.finditer(raw):
        for item in json.loads(match[1]).get("@graph", []):
            if item.get("@type") != "Product":
                continue
            sku, mpn = item.get("sku"), item.get("mpn")
            if not sku or not mpn or (sku, mpn) != (native.get("productCode"), native.get("productModel")):
                continue
            offer = item.get("offers", {})
            stock = offer.get("inventoryLevel", {}).get("value")
            return dict(mpn=mpn, sku=sku, brand=item.get("brand", {}).get("name"),
                        published_unit_price=offer.get("price"), currency=offer.get("priceCurrency"),
                        catalogue_stock=stock, catalogue_moq=native.get("minBuyNumber"),
                        factory_pack=native.get("productMinEncapsulationNumber"),
                        warehouse_stock=data["webData"].get("totalStockNumber"),
                        page_generated_at=data.get("pageGeneratedAt"))
    return None


def excerpts(url, raw):
    try:
        record = product(url, raw)
    except (ValueError, KeyError, AttributeError, TypeError):
        return ""
    if not record:
        return ""
    body = raw.decode("utf-8", errors="replace")
    terms = dict(mpn=record["mpn"], sku=record["sku"], productModel=record["mpn"],
                 priceCurrency=record["currency"], price=record["published_unit_price"],
                 minBuyNumber=record["catalogue_moq"],
                 productMinEncapsulationNumber=record["factory_pack"],
                 totalStockNumber=record["warehouse_stock"])
    fragments = []
    for field, value in terms.items():
        if value is None:
            continue
        encoded = json.dumps(value, ensure_ascii=False)
        bound = r"(?![\d.])" if isinstance(value, (int, float)) else ""
        matched = re.search(r'"' + field + r'":\s*' + re.escape(encoded) + bound, body)
        if matched:
            fragments.append(matched[0])
    return "\n".join(fragments)
