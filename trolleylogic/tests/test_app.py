"""Integration tests for TrolleyLogic's local stdlib web app (app.py)."""

from __future__ import annotations

import json
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import AppState, create_server

FIXTURES = ROOT / "tests" / "fixtures" / "sample_receipts"


@pytest.fixture()
def live_url():
    server = create_server(host="127.0.0.1", port=0, state=AppState())
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


def _get(url: str) -> tuple[int, bytes]:
    with urllib.request.urlopen(url) as resp:
        return resp.status, resp.read()


def _post_json(url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def test_static_pages_and_initial_state(live_url: str) -> None:
    status, html = _get(f"{live_url}/")
    assert status == 200
    assert b"TrolleyLogic" in html
    assert b"ClawsOfTech" not in html

    status, state_bytes = _get(f"{live_url}/api/state")
    assert status == 200
    state = json.loads(state_bytes.decode("utf-8"))
    assert len(state["catalogue"]) >= 6
    assert len(state["sample_receipts"]) == 3


def test_whatsapp_and_optimizer_endpoints(live_url: str) -> None:
    f1 = _post_json(f"{live_url}/api/whatsapp", {"message": "10kg rice"})
    assert f1["flow"] == "flow_1_cheapest_any_brand"
    assert "Spekko" in f1["reply"]

    f2 = _post_json(f"{live_url}/api/whatsapp", {"message": "Tastic 10kg rice"})
    assert f2["flow"] == "flow_2_brand_specific"
    assert "Checkers" in f2["reply"]

    opt = _post_json(
        f"{live_url}/api/optimize",
        {
            "items": [
                {"product_id": "p_spekko_10", "quantity": 1},
                {"product_id": "p_clover_milk_2", "quantity": 2},
                {"product_id": "p_sunfoil_2", "quantity": 1},
            ],
            "max_stores": None,
        },
    )
    assert opt["optimization"]["recommended_strategy"] == "split_store"
    assert opt["optimization"]["split_total"] == 247.0


def test_receipt_processing_and_closed_list_protection(live_url: str) -> None:
    pnp_text = (FIXTURES / "pnp_sample.txt").read_text(encoding="utf-8")
    before = json.loads(_get(f"{live_url}/api/state")[1].decode("utf-8"))
    closed_before = next(sl for sl in before["shopping_lists"] if sl["id"] == "list_jan_closed")

    res = _post_json(
        f"{live_url}/api/receipt",
        {"raw_text": pnp_text, "attached_list_id": "list_monthly"},
    )
    assert res["analysis"]["store"] == "Pick n Pay"
    assert res["audit"]["attached_updated"] is True
    assert "list_midweek" in res["audit"]["updated_open_list_ids"]
    assert "list_jan_closed" in res["audit"]["skipped_closed_list_ids"]
    assert "10%" in res["whatsapp_reply"]

    closed_after = next(
        sl for sl in res["state"]["shopping_lists"] if sl["id"] == "list_jan_closed"
    )
    assert closed_after == closed_before

    updated_spekko = next(p for p in res["state"]["catalogue"] if p["id"] == "p_spekko_10")
    assert updated_spekko["price"] == 130.9
    assert updated_spekko["source"] == "receipt"
    assert updated_spekko["store_prices"]["Pick n Pay"]["price"] == 130.9

    # Duplicating closed list creates an OPEN copy using latest best store price (Shoprite R119.00).
    dup = _post_json(f"{live_url}/api/lists/duplicate", {"list_id": "list_jan_closed"})
    assert dup["list"]["status"] == "OPEN"
    rice_item = next(i for i in dup["list"]["items"] if i["product_id"] == "p_spekko_10")
    assert rice_item["estimated_price"] == 119.0

    # Closing an OPEN list locks it.
    closed = _post_json(f"{live_url}/api/lists/close", {"list_id": dup["list"]["id"]})
    assert closed["list"]["status"] == "CLOSED"

    # Reset restores seed state.
    reset_state = _post_json(f"{live_url}/api/reset", {})
    assert all(p["source"] == "scraper" for p in reset_state["catalogue"])
