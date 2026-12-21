# HEEJAE Product Feed

ChatGPT Business Hub product feed for **HEEJAE (희재)**, generated from the Sixshop Pro Meta Catalog feed of the official store (`https://www.heejae.co.kr`).

- Source: Sixshop Pro Meta Catalog (`http://contents.sixshop.io/heejae/ep/meta-catalog/ep.txt`, 7 SKUs)
- Target spec: [OpenAI product feed schema](https://developers.openai.com/commerce/specs/file-upload/products) (JSONL / CSV, UTF-8)
- Feed contents: 5 fragrance products — `ARCHIVE DUO` plus four 50 ml eaux de parfum (노랑무궁화, 대추, 엉겅퀴, 민들레). The free sample card (`시향지 서비스`) and shopping bag (`쇼핑백`) from the source are excluded.

## Files

| Path | Description |
| --- | --- |
| `docs/products.jsonl` | Main feed. 5 products, one JSON object per line, UTF-8. |
| `docs/products.jsonl.gz` | Gzip-compressed copy of the same JSONL (same lines after decompression). |
| `docs/products.csv` | CSV copy of the same 5 products. |
| `scripts/build_feed.py` | Generator. Downloads the Sixshop TSV, converts it, and rewrites all three files above. |
| `README.md` | This file. |

Raw feed URLs:

- `https://raw.githubusercontent.com/dpdlcpdl-eng/heejae-product-feed/main/docs/products.jsonl`
- `https://raw.githubusercontent.com/dpdlcpdl-eng/heejae-product-feed/main/docs/products.jsonl.gz`
- `https://raw.githubusercontent.com/dpdlcpdl-eng/heejae-product-feed/main/docs/products.csv`

## Products in the feed

| item_id | title | price | sale_price | url |
| --- | --- | --- | --- | --- |
| `7PQKLDL4TNRS` | HEEJAE ARCHIVE DUO 오 드 퍼퓸 대추 & 노랑무궁화 50ml × 2 | 166000 KRW | 109000 KRW | https://www.heejae.co.kr/products/archive-duo |
| `7825DEMWWUDC` | HEEJAE 오 드 퍼퓸 노랑무궁화 50ml | 83000 KRW | — | https://www.heejae.co.kr/products/nolangmugung |
| `XZ3X2N5CXZ2F` | HEEJAE 오 드 퍼퓸 대추 50ml | 83000 KRW | — | https://www.heejae.co.kr/products/daechu |
| `9LLDNY6C462B` | HEEJAE 오 드 퍼퓸 엉겅퀴 50ml | 83000 KRW | — | https://www.heejae.co.kr/products/eonggeongkwi |
| `UYAKAJE8YPA9` | HEEJAE 오 드 퍼퓸 민들레 50ml | 83000 KRW | — | https://www.heejae.co.kr/products/mindeulle |

## Feed fields

Required fields (per the OpenAI schema): `item_id`, `title`, `description`, `url`, `brand`, `seller_name`, `image_url`, `availability`, `price`, `target_countries`, `store_country`.

Optional fields supplied:

| Field | Value |
| --- | --- |
| `seller_url` | `https://www.heejae.co.kr` |
| `additional_image_urls` | 1–2 extra images per product (array in JSONL, comma-separated in CSV) |
| `sale_price` | Only when a sale price is lower than `price` (currently `ARCHIVE DUO`: 109000 KRW) |
| `condition` | `new` |
| `product_category` | `Beauty & Personal Care > Fragrance > Perfume` |
| `shipping_price` | `0 KRW` for orders of 50,000 KRW or more, otherwise `3000 KRW` (all current products: `0 KRW`) |
| `accepts_returns` | `true` |
| `return_deadline_in_days` | `7` |
| `return_policy` | `https://www.heejae.co.kr/benefit` |
| `is_eligible_search` | `true` |
| `target_countries` / `store_country` | `["KR"]` / `KR` |

## Conversion rules

- Keep only source rows with `status = active` and a positive price.
- Exclude `6AB4SEEQCVBL` (시향지 서비스) and `BSZY4DKJF2WK` (쇼핑백), and any title containing `시향지`, `쇼핑백`, or `개인결제`.
- `title` (feed only — homepage product names are unchanged): `HEEJAE {source title} 50ml`; `ARCHIVE DUO` uses the fixed title `HEEJAE ARCHIVE DUO 오 드 퍼퓸 대추 & 노랑무궁화 50ml × 2`. Truncated to 150 characters.
- `description`: source description, whitespace collapsed, truncated to 5,000 characters.
- `url`: Sixshop item URL resolved to its canonical slug, e.g. `/products/7PQKLDL4TNRS` → `/products/archive-duo`, then written on the `www.` host (`https://www.heejae.co.kr/...`) to match the domain verified in Business Hub.
- `price` / `sale_price`: `{amount} KRW` (no thousands separators). `sale_price` is written only when `0 < sale < price`.
- `availability`: `in stock` → `in_stock` (also maps `out of stock` → `out_of_stock`, `preorder`/`pre-order` → `pre_order`, `backorder` → `backorder`; anything else → `unknown`).
- Images and prices come straight from the Sixshop catalog; nothing is edited by hand in `docs/`.

## Automatic update

- **Schedule:** daily at **06:00 (Asia/Seoul)**.
- **Mechanism:** the scheduled job lives outside this repository (in the owner's workspace). At each run it downloads the source TSV and compares its SHA-256 with the previous value; when nothing changed it exits without doing anything. When the source changed it runs `python3 scripts/build_feed.py`, checks the result (at least 4 product records, positive `KRW` prices, valid `availability` values, image URLs reachable), and commits `docs/products.jsonl`, `docs/products.jsonl.gz`, and `docs/products.csv` to `main`.
- This repository has **no GitHub Actions workflow**; nothing runs inside GitHub.
- `docs/` is overwritten only by the generator — edit `scripts/build_feed.py` or the Sixshop source, not the generated files.

## Regenerate manually

```bash
python3 scripts/build_feed.py
```

- Python 3.10+ (uses `list[dict]` / `int | None` type hints).
- Needs outbound HTTPS access to `contents.sixshop.io` (source TSV) and `www.heejae.co.kr` (canonical URL resolution via `HEAD`).
- Output is written to `docs/products.jsonl`, `docs/products.jsonl.gz`, `docs/products.csv`.

## Quick validation

```bash
python3 - <<'PY'
import json
recs = [json.loads(line) for line in open("docs/products.jsonl", encoding="utf-8")]
assert len(recs) >= 4
for r in recs:
    assert r["price"].endswith(" KRW") and r["availability"] == "in_stock"
    assert r["url"].startswith("https://www.heejae.co.kr/")
print(len(recs), "products OK")
PY
```
