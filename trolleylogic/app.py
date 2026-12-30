"""Local interactive web application for TrolleyLogic (pure Python stdlib).

Run from ``trolleylogic/`` with::

    python app.py

Then open http://127.0.0.1:8000 in your browser.
"""

from __future__ import annotations

import argparse
import copy
import json
import mimetypes
import sys
import threading
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence_engine.cheapest.unit_price_calculator import (
    compute_effective_price,
    compute_unit_price_info,
)
from intelligence_engine.suggestions.split_store_optimizer import (
    format_split_store_summary,
    optimize_split_store,
)
from intelligence_engine.whatsapp_router import route_whatsapp_query
from receipt_intelligence.insights.discount_analysis import analyse_discount_history
from receipt_intelligence.insights.personal_inflation import compute_personal_inflation
from receipt_intelligence.insights.receipt_insights import (
    analyse_receipt_lines,
    apply_receipt_updates,
    build_whatsapp_receipt_reply,
)
from receipt_intelligence.ocr.text_cleaning import clean_ocr_lines

SEED_PATH = ROOT / "data" / "seed_demo.json"
STATIC_DIR = ROOT / "static"
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "sample_receipts"


def _load_sample_receipts() -> list[dict[str, str]]:
    samples: list[dict[str, str]] = []
    if not FIXTURES_DIR.exists():
        return samples
    label_map = {
        "shoprite_sample.txt": "Shoprite (Jan 2026)",
        "pnp_sample.txt": "Pick n Pay (Feb 2026)",
        "checkers_sample.txt": "Checkers Hyper (Mar 2026)",
    }
    for path in sorted(FIXTURES_DIR.glob("*.txt")):
        samples.append(
            {
                "id": path.stem,
                "label": label_map.get(path.name, path.stem.replace("_", " ").title()),
                "filename": path.name,
                "raw_text": path.read_text(encoding="utf-8"),
            }
        )
    return samples


def _recalc_list_estimated(slist: dict[str, Any]) -> None:
    est = sum(
        float(item.get("estimated_price") or 0.0) * float(item.get("quantity", 1) or 1)
        for item in slist.get("items", [])
    )
    totals = slist.setdefault("totals", {})
    totals["estimated_total"] = round(est, 2)
    totals.setdefault("actual_total", None)
    totals.setdefault("discount_total", 0.0)
    totals.setdefault("savings", 0.0)


def _enrich_product(product: dict[str, Any]) -> dict[str, Any]:
    enriched = copy.deepcopy(product)
    # Compute lowest active price across store_prices when available.
    store_prices = enriched.get("store_prices") or {}
    best_price: float | None = compute_effective_price(enriched)
    best_store: str | None = enriched.get("store")
    for store_name, detail in store_prices.items():
        if isinstance(detail, dict):
            eff = compute_effective_price(detail)
        else:
            eff = float(detail) if detail is not None else None
        if eff is not None and (best_price is None or eff < best_price):
            best_price = eff
            best_store = store_name
    enriched["effective_price"] = best_price
    enriched["cheapest_store"] = best_store
    info = compute_unit_price_info({**enriched, "price": best_price, "promo_price": None})
    if info is not None:
        enriched["unit_price"] = info["unit_price"]
        enriched["unit_label"] = info["unit_label"]
    else:
        enriched["unit_price"] = None
        enriched["unit_label"] = None
    return enriched


class AppState:
    """Thread-safe in-memory state seeded from ``data/seed_demo.json``."""

    def __init__(self, seed_path: Path = SEED_PATH) -> None:
        self._lock = threading.Lock()
        self._seed_path = seed_path
        self._sample_receipts = _load_sample_receipts()
        self.reset()

    def reset(self) -> None:
        seed = json.loads(self._seed_path.read_text(encoding="utf-8"))
        with self._lock:
            self.catalogue: list[dict[str, Any]] = copy.deepcopy(seed["products"])
            self.combos: list[dict[str, Any]] = copy.deepcopy(seed["combos"])
            self.receipt_history: list[dict[str, Any]] = copy.deepcopy(seed["receipt_history"])
            self.shopping_lists: list[dict[str, Any]] = copy.deepcopy(seed["shopping_lists"])

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "catalogue": [_enrich_product(p) for p in self.catalogue],
                "combos": copy.deepcopy(self.combos),
                "shopping_lists": copy.deepcopy(self.shopping_lists),
                "receipt_history": copy.deepcopy(self.receipt_history),
                "discount_summary": analyse_discount_history(self.receipt_history),
                "inflation_insights": compute_personal_inflation(self.receipt_history),
                "sample_receipts": copy.deepcopy(self._sample_receipts),
            }

    def handle_whatsapp(self, message: str) -> dict[str, Any]:
        with self._lock:
            return route_whatsapp_query(
                message,
                self.catalogue,
                combos=self.combos,
            )

    def handle_optimize(self, items: list[dict[str, Any]], max_stores: int | None) -> dict[str, Any]:
        with self._lock:
            by_id = {str(p["id"]): p for p in self.catalogue if "id" in p}
            basket: list[dict[str, Any]] = []
            for raw in items:
                pid = str(raw.get("product_id") or "")
                qty = max(1, int(raw.get("quantity", 1) or 1))
                prod = by_id.get(pid)
                if prod is None:
                    continue
                basket.append(
                    {
                        "product_id": pid,
                        "name": prod["name"],
                        "brand": prod.get("brand"),
                        "category": prod.get("category"),
                        "size": prod.get("size"),
                        "quantity": qty,
                    }
                )
            optimization = optimize_split_store(
                basket,
                self.catalogue,
                max_stores=max_stores,
                parent_list_id="basket_builder",
            )
            return {
                "optimization": optimization,
                "summary_text": format_split_store_summary(optimization),
            }

    def handle_receipt(self, raw_text: str, attached_list_id: str | None) -> dict[str, Any]:
        lines = clean_ocr_lines(raw_text)
        if not lines:
            raise ValueError("Receipt text is empty.")
        with self._lock:
            analysis = analyse_receipt_lines(lines, catalogue=self.catalogue)
            result = apply_receipt_updates(
                analysis,
                catalogue=self.catalogue,
                shopping_lists=self.shopping_lists,
                attached_list_id=attached_list_id or None,
                add_missing_items=True,
                create_missing_products=True,
            )
            self.catalogue = result["catalogue"]
            self.shopping_lists = result["shopping_lists"]
            receipt_record = {**copy.deepcopy(analysis), "id": f"rcpt_{uuid.uuid4().hex[:8]}"}
            self.receipt_history.append(receipt_record)

            inflation = compute_personal_inflation(self.receipt_history)
            matched_ids = {
                str(item["product_id"])
                for item in analysis.get("items", [])
                if item.get("product_id")
            }
            relevant_inflation = [ins for ins in inflation if str(ins["product_id"]) in matched_ids]
            whatsapp_reply = build_whatsapp_receipt_reply(analysis, relevant_inflation or inflation)

            return {
                "analysis": analysis,
                "audit": result["audit"],
                "whatsapp_reply": whatsapp_reply,
                "inflation_insights": relevant_inflation,
                "state": {
                    "catalogue": [_enrich_product(p) for p in self.catalogue],
                    "shopping_lists": copy.deepcopy(self.shopping_lists),
                    "receipt_history": copy.deepcopy(self.receipt_history),
                    "discount_summary": analyse_discount_history(self.receipt_history),
                    "inflation_insights": inflation,
                },
            }

    def close_list(self, list_id: str) -> dict[str, Any]:
        with self._lock:
            target = next((sl for sl in self.shopping_lists if sl["id"] == list_id), None)
            if target is None:
                raise KeyError(f"List not found: {list_id}")
            target["status"] = "CLOSED"
            return copy.deepcopy(target)

    def duplicate_list(self, list_id: str) -> dict[str, Any]:
        with self._lock:
            source = next((sl for sl in self.shopping_lists if sl["id"] == list_id), None)
            if source is None:
                raise KeyError(f"List not found: {list_id}")
            by_id = {str(p["id"]): _enrich_product(p) for p in self.catalogue if "id" in p}
            new_items: list[dict[str, Any]] = []
            for item in source.get("items", []):
                pid = str(item.get("product_id") or "")
                latest_prod = by_id.get(pid)
                latest_price = (
                    latest_prod["effective_price"]
                    if latest_prod and latest_prod["effective_price"] is not None
                    else item.get("estimated_price")
                )
                new_items.append(
                    {
                        "product_id": item.get("product_id"),
                        "name": item.get("name"),
                        "quantity": item.get("quantity", 1),
                        "estimated_price": latest_price,
                        "actual_price": None,
                        "status": "pending",
                    }
                )
            new_list = {
                "id": f"list_{uuid.uuid4().hex[:6]}",
                "name": f"{source.get('name', 'Shopping List')} (Copy)",
                "status": "OPEN",
                "items": new_items,
                "discounts": [],
                "totals": {},
            }
            _recalc_list_estimated(new_list)
            self.shopping_lists.insert(0, new_list)
            return copy.deepcopy(new_list)


def create_server(host: str = "127.0.0.1", port: int = 8000, state: AppState | None = None) -> ThreadingHTTPServer:
    """Create and configure the TrolleyLogic local HTTP server."""
    app_state = state or AppState()

    class TrolleyLogicHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            sys.stderr.write(f"[TrolleyLogic] {self.address_string()} - {format % args}\n")

        def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8"))

        def _serve_static(self, rel_path: str) -> None:
            target = (STATIC_DIR / rel_path).resolve()
            if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
                return
            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/index.html"}:
                self._serve_static("index.html")
                return
            if parsed.path.startswith("/static/"):
                self._serve_static(parsed.path.removeprefix("/static/"))
                return
            if parsed.path == "/api/state":
                self._send_json(app_state.snapshot())
                return
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                body = self._read_json()
                if parsed.path == "/api/whatsapp":
                    self._send_json(app_state.handle_whatsapp(str(body.get("message", ""))))
                    return
                if parsed.path == "/api/optimize":
                    max_stores_raw = body.get("max_stores")
                    max_stores = int(max_stores_raw) if max_stores_raw not in (None, "", "all") else None
                    self._send_json(app_state.handle_optimize(body.get("items", []), max_stores=max_stores))
                    return
                if parsed.path == "/api/receipt":
                    result = app_state.handle_receipt(
                        str(body.get("raw_text", "")),
                        body.get("attached_list_id"),
                    )
                    self._send_json(result)
                    return
                if parsed.path == "/api/lists/close":
                    updated = app_state.close_list(str(body.get("list_id", "")))
                    self._send_json({"list": updated, "shopping_lists": app_state.snapshot()["shopping_lists"]})
                    return
                if parsed.path == "/api/lists/duplicate":
                    created = app_state.duplicate_list(str(body.get("list_id", "")))
                    self._send_json({"list": created, "shopping_lists": app_state.snapshot()["shopping_lists"]})
                    return
                if parsed.path == "/api/reset":
                    app_state.reset()
                    self._send_json(app_state.snapshot())
                    return
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            except KeyError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.NOT_FOUND)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON body."}, status=HTTPStatus.BAD_REQUEST)

    return ThreadingHTTPServer((host, port), TrolleyLogicHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the TrolleyLogic local interactive app.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the web browser")
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port)
    url = f"http://{args.host}:{args.port}"
    print(f"TrolleyLogic is running at {url}")
    print("Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping TrolleyLogic...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
