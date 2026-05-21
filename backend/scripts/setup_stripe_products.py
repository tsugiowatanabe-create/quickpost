"""Stripe に Quickpost の料金プラン (Product + Price) を作成するスクリプト。

- Standard ¥980 / 月
- Pro     ¥2,980 / 月

実行:
    python -m scripts.setup_stripe_products

実行が完了すると、生成された Price ID を表示するので、
`.env` の `STRIPE_PRICE_STANDARD` / `STRIPE_PRICE_PRO` に貼り付けてください。

冪等性: 同じ "lookup_key" を持つ Price が既にある場合は再利用します。
"""

from __future__ import annotations

import sys

from app.config import settings


PLANS = [
    {
        "lookup_key": "quickpost_standard_monthly",
        "product_name": "Quickpost Standard",
        "product_description": "月 50 記事生成 / 90 日保存 / アフィリエイト自動挿入",
        "unit_amount": 980,
        "currency": "jpy",
        "env_key": "STRIPE_PRICE_STANDARD",
    },
    {
        "lookup_key": "quickpost_pro_monthly",
        "product_name": "Quickpost Pro",
        "product_description": "月 200 記事 / 無制限保存 / 1 日 1 回 自動投稿",
        "unit_amount": 2980,
        "currency": "jpy",
        "env_key": "STRIPE_PRICE_PRO",
    },
]


def _find_existing_price(stripe, lookup_key: str):
    res = stripe.Price.list(lookup_keys=[lookup_key], active=True, limit=1)
    if res and res.data:
        return res.data[0]
    return None


def _find_or_create_product(stripe, name: str, description: str):
    res = stripe.Product.list(limit=100, active=True)
    for p in res.auto_paging_iter():
        if p.name == name:
            return p
    return stripe.Product.create(name=name, description=description)


def main() -> int:
    if not settings.STRIPE_SECRET_KEY:
        print("ERROR: STRIPE_SECRET_KEY is not configured in .env", file=sys.stderr)
        return 1

    try:
        import stripe  # type: ignore
    except ImportError:
        print("ERROR: stripe package is not installed. pip install stripe", file=sys.stderr)
        return 1

    stripe.api_key = settings.STRIPE_SECRET_KEY

    print("Setting up Quickpost products on Stripe...\n")
    results: dict[str, str] = {}

    for plan in PLANS:
        print(f"-- {plan['product_name']} ({plan['unit_amount']} {plan['currency'].upper()} / month)")

        existing = _find_existing_price(stripe, plan["lookup_key"])
        if existing is not None:
            print(f"   existing price found: {existing.id} (skipping create)\n")
            results[plan["env_key"]] = existing.id
            continue

        product = _find_or_create_product(
            stripe, plan["product_name"], plan["product_description"]
        )

        price = stripe.Price.create(
            unit_amount=plan["unit_amount"],
            currency=plan["currency"],
            recurring={"interval": "month"},
            product=product.id,
            lookup_key=plan["lookup_key"],
            nickname=plan["product_name"],
        )
        print(f"   product: {product.id}")
        print(f"   price:   {price.id}\n")
        results[plan["env_key"]] = price.id

    print("=" * 60)
    print("Add the following to your .env (or production secrets):")
    print("=" * 60)
    for env_key, price_id in results.items():
        print(f"{env_key}={price_id}")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
