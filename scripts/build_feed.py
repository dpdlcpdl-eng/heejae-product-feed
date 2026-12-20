#!/usr/bin/env python3
"""
Fetch HEEJAE Sixshop Pro Meta Catalog feed (TSV) and convert to
OpenAI ChatGPT Business Hub Product Feed (JSONL + CSV).
"""

import csv
import gzip
import io
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

SOURCE_URL = "http://contents.sixshop.io/heejae/ep/meta-catalog/ep.txt"
OUT_DIR = Path(__file__).resolve().parent.parent / "docs"

EXCLUDED_IDS = {"6AB4SEEQCVBL", "BSZY4DKJF2WK"}  # 시향지 서비스(0원), 쇼핑백(단품 제외)
EXCLUDED_TITLE_KEYWORDS = ("시향지", "쇼핑백", "개인결제")

ARCHIVE_DUO_ID = "7PQKLDL4TNRS"
ARCHIVE_DUO_TITLE = "HEEJAE ARCHIVE DUO 오 드 퍼퓸 대추 & 노랑무궁화 50ml × 2"
VOLUME_SUFFIX = " 50ml"

AVAILABILITY_MAP = {
    "in stock": "in_stock",
    "out of stock": "out_of_stock",
    "preorder": "pre_order",
    "pre-order": "pre_order",
    "backorder": "backorder",
}


def fetch_tsv(url: str) -> list[dict[str, str]]:
    req = urllib.request.Request(url, headers={"User-Agent": "HEEJAE-Feed-Builder/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw), delimiter="\t")
    return list(reader)


def resolve_canonical_url(url: str) -> str:
    clean = url.strip()
    if clean.startswith("http://"):
        clean = "https://" + clean[len("http://") :]
    try:
        req = urllib.request.Request(clean, method="HEAD", headers={"User-Agent": "HEEJAE-Feed-Builder/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            final_url = resp.geturl().split("?")[0]
            if final_url.startswith("https://heejae.co.kr/"):
                final_url = "https://www.heejae.co.kr/" + final_url[len("https://heejae.co.kr/") :]
            return final_url
    except Exception:
        if clean.startswith("https://heejae.co.kr/"):
            clean = "https://www.heejae.co.kr/" + clean[len("https://heejae.co.kr/") :]
        return clean


def parse_krw(value: str) -> int | None:
    m = re.search(r"(\d+(?:\.\d+)?)", value or "")
    if not m:
        return None
    return int(float(m.group(1)))


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def format_title(item_id: str, title: str) -> str:
    """Feed title only (homepage product names are left untouched)."""
    if item_id == ARCHIVE_DUO_ID:
        return ARCHIVE_DUO_TITLE[:150]
    formatted = title
    if not formatted.startswith("HEEJAE"):
        formatted = f"HEEJAE {formatted}"
    if not formatted.endswith("50ml"):
        formatted = f"{formatted}{VOLUME_SUFFIX}"
    return formatted[:150]


def build_records(rows: list[dict[str, str]]) -> list[dict]:
    records = []
    for row in rows:
        item_id = (row.get("id") or "").strip()
        title = clean_text(row.get("title") or "")
        status = (row.get("status") or "").strip().lower()

        if not item_id or not title or status != "active":
            continue
        if item_id in EXCLUDED_IDS or any(k in title for k in EXCLUDED_TITLE_KEYWORDS):
            continue

        price_num = parse_krw(row.get("price") or "")
        if not price_num or price_num <= 0:
            continue

        sale_num = parse_krw(row.get("sale_price") or "")
        avail_raw = (row.get("availability") or "").strip().lower()
        availability = AVAILABILITY_MAP.get(avail_raw, "unknown")

        link = resolve_canonical_url(row.get("link") or "")
        image_url = (row.get("image_link") or "").strip()
        add_imgs = [u.strip() for u in (row.get("additional_image_link") or "").split(",") if u.strip()]

        description = clean_text(row.get("description") or title)

        feed_title = format_title(item_id, title)

        rec = {
            "item_id": item_id,
            "title": feed_title,
            "description": description[:5000],
            "url": link,
            "brand": "HEEJAE",
            "seller_name": "HEEJAE (희재)",
            "seller_url": "https://www.heejae.co.kr",
            "image_url": image_url,
            "availability": availability,
            "price": f"{price_num} KRW",
            "condition": "new",
            "product_category": "Beauty & Personal Care > Fragrance > Perfume",
            "shipping_price": "0 KRW" if (sale_num or price_num) >= 50000 else "3000 KRW",
            "accepts_returns": True,
            "return_deadline_in_days": 7,
            "return_policy": "https://www.heejae.co.kr/benefit",
            "target_countries": ["KR"],
            "store_country": "KR",
            "is_eligible_search": True,
        }
        if add_imgs:
            rec["additional_image_urls"] = add_imgs
        if sale_num and 0 < sale_num < price_num:
            rec["sale_price"] = f"{sale_num} KRW"

        records.append(rec)
    return records


def write_outputs(records: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. JSONL & JSONL.GZ
    jsonl_path = OUT_DIR / "products.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    jsonl_gz_path = OUT_DIR / "products.jsonl.gz"
    with gzip.open(jsonl_gz_path, "wt", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 2. CSV (OpenAI spec compatible)
    csv_fields = [
        "item_id",
        "title",
        "description",
        "url",
        "brand",
        "seller_name",
        "seller_url",
        "image_url",
        "additional_image_urls",
        "availability",
        "price",
        "sale_price",
        "condition",
        "product_category",
        "shipping_price",
        "accepts_returns",
        "return_deadline_in_days",
        "return_policy",
        "target_countries",
        "store_country",
        "is_eligible_search",
    ]
    csv_path = OUT_DIR / "products.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for rec in records:
            row = {}
            for k in csv_fields:
                v = rec.get(k)
                if v is None:
                    row[k] = ""
                elif k == "additional_image_urls":
                    row[k] = ",".join(v)
                elif k == "target_countries":
                    row[k] = json.dumps(v)
                elif isinstance(v, bool):
                    row[k] = "true" if v else "false"
                else:
                    row[k] = str(v)
            writer.writerow(row)


def main() -> None:
    rows = fetch_tsv(SOURCE_URL)
    records = build_records(rows)
    if not records:
        raise RuntimeError("No valid product records generated from Sixshop Pro feed")
    write_outputs(records)
    print(f"Generated {len(records)} products -> {OUT_DIR / 'products.jsonl'} & products.csv")


if __name__ == "__main__":
    main()
