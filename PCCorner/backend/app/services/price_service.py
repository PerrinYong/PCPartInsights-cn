import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.product_catalog_service import catalog_service


class PriceService:
    def __init__(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[4]

    def build_prices(self, items: Dict[str, str]) -> Dict[str, Any]:
        normalized = self._load_latest_normalized()
        if normalized is None:
            return {"total": 0.0, "line_items": self._empty_lines(items)}

        listings = self._as_dict_list(normalized.get("listings"))
        offers = self._as_dict_list(normalized.get("offers"))

        listings_by_sku: Dict[str, List[Dict[str, Any]]] = {}
        for listing in listings:
            sku = str(listing.get("channel_sku") or "").strip().lower()
            if sku:
                listings_by_sku.setdefault(sku, []).append(listing)

        offers_by_listing: Dict[str, Dict[str, Any]] = {}
        for offer in offers:
            listing_id = str(offer.get("listing_id") or "")
            if listing_id:
                offers_by_listing[listing_id] = offer

        line_items: List[Dict[str, Any]] = []
        total = 0.0

        for category, product_id in items.items():
            rec = catalog_service.get_part(product_id)
            part_numbers = rec.get("part_numbers", []) if rec else []

            best = self._find_best_offer(
                part_numbers, listings_by_sku, offers_by_listing
            )
            if best is None:
                line_items.append(
                    {
                        "category": category,
                        "product_id": product_id,
                        "merchant": None,
                        "price": None,
                        "buy_url": None,
                    }
                )
                continue

            price = best.get("price")
            if isinstance(price, (int, float)):
                total += float(price)

            line_items.append(
                {
                    "category": category,
                    "product_id": product_id,
                    "merchant": best.get("merchant"),
                    "price": price,
                    "buy_url": best.get("buy_url"),
                }
            )

        return {"total": round(total, 2), "line_items": line_items}

    def part_price_history(self, product_id: str, days: int = 30) -> Dict[str, Any]:
        rec = catalog_service.get_part(product_id)
        if rec is None:
            return {"product_id": product_id, "days": days, "points": []}

        part_numbers = [
            str(x).strip().lower()
            for x in rec.get("part_numbers", [])
            if str(x).strip()
        ]
        if not part_numbers:
            return {"product_id": product_id, "days": days, "points": []}

        root = self.repo_root / "market_facts" / "normalized" / "jd_union"
        if not root.exists():
            return {"product_id": product_id, "days": days, "points": []}

        points: List[Dict[str, Any]] = []
        day_dirs = sorted([p for p in root.iterdir() if p.is_dir()], reverse=True)[
            : max(days, 1)
        ]
        target_skus = set(part_numbers)

        for day_dir in sorted(day_dirs):
            day = day_dir.name
            prices: List[float] = []

            for file_path in day_dir.glob("*.normalized.json"):
                payload = self._read_json(file_path)
                if payload is None:
                    continue
                listings = self._as_dict_list(payload.get("listings"))
                offers = self._as_dict_list(payload.get("offers"))

                listing_id_by_sku: Dict[str, List[str]] = {}
                for listing in listings:
                    sku = str(listing.get("channel_sku") or "").strip().lower()
                    if sku and sku in target_skus:
                        listing_id = str(listing.get("listing_id") or "")
                        if listing_id:
                            listing_id_by_sku.setdefault(sku, []).append(listing_id)

                matched_listing_ids = {
                    lid for lids in listing_id_by_sku.values() for lid in lids
                }
                if not matched_listing_ids:
                    continue

                for offer in offers:
                    listing_id = str(offer.get("listing_id") or "")
                    if listing_id not in matched_listing_ids:
                        continue
                    price = offer.get("final_price")
                    if isinstance(price, (int, float)):
                        prices.append(float(price))

            if prices:
                prices.sort()
                points.append(
                    {
                        "day": day,
                        "min_price": round(prices[0], 2),
                        "median_price": round(prices[len(prices) // 2], 2),
                        "sample_size": len(prices),
                    }
                )

        return {"product_id": product_id, "days": days, "points": points}

    def _find_best_offer(
        self,
        part_numbers: List[str],
        listings_by_sku: Dict[str, List[Dict[str, Any]]],
        offers_by_listing: Dict[str, Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        candidates: List[Dict[str, Any]] = []
        for raw in part_numbers:
            sku = str(raw or "").strip().lower()
            if not sku:
                continue
            for listing in listings_by_sku.get(sku, []):
                listing_id = str(listing.get("listing_id") or "")
                offer = offers_by_listing.get(listing_id)
                if offer is None:
                    continue
                price = offer.get("final_price")
                if not isinstance(price, (int, float)):
                    continue
                candidates.append(
                    {
                        "price": float(price),
                        "merchant": str(listing.get("shop_name") or "") or None,
                        "buy_url": str(listing.get("buy_url") or "") or None,
                    }
                )

        if not candidates:
            return None
        candidates.sort(key=lambda x: float(x.get("price") or 0.0))
        return candidates[0]

    def _load_latest_normalized(self) -> Optional[Dict[str, Any]]:
        root = self.repo_root / "market_facts" / "normalized" / "jd_union"
        if not root.exists():
            return None

        day_dirs = sorted([p for p in root.iterdir() if p.is_dir()], reverse=True)
        for day_dir in day_dirs:
            files = sorted(day_dir.glob("*.normalized.json"), reverse=True)
            for file_path in files:
                payload = self._read_json(file_path)
                if payload is not None:
                    return payload
        return None

    @staticmethod
    def _read_json(path: Path) -> Optional[Dict[str, Any]]:
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict):
            return payload
        return None

    @staticmethod
    def _as_dict_list(value: Any) -> List[Dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [x for x in value if isinstance(x, dict)]

    @staticmethod
    def _empty_lines(items: Dict[str, str]) -> List[Dict[str, Any]]:
        return [
            {
                "category": category,
                "product_id": product_id,
                "merchant": None,
                "price": None,
                "buy_url": None,
            }
            for category, product_id in items.items()
        ]


price_service = PriceService()
