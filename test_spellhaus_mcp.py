#!/usr/bin/env python3
"""Unit tests for spellhaus_mcp.py (runs cleanly under /usr/bin/python3)."""

from __future__ import annotations

import json
import unittest
from typing import Any, Dict, Optional, Tuple

import spellhaus_mcp as mcp


FIXTURES: Dict[str, Dict[str, Any]] = {
    mcp.ENDPOINTS["cms_ktags"]: {
        "dataset_id": "spellhaus-cms-fire-safety-ktags-10-state-2026-12",
        "combined_summary": {
            "states_covered": 10,
            "active_skilled_nursing_facilities": 6991,
            "cited_facilities": 1741,
            "total_k_tag_citations": 8013,
        },
        "by_state": {
            "CA": {"state": "CA", "total_k_tag_citations": 2033},
            "TX": {"state": "TX", "total_k_tag_citations": 1376},
            "FL": {"state": "FL", "total_k_tag_citations": 339},
        },
        "core_five_contractor_k_tags": [
            {"k_tag": "K-0353", "title": "Sprinkler System - Maintenance and Testing", "trade_bucket": "Sprinkler & Suppression", "total_citations": 798},
            {"k_tag": "K-0521", "title": "HVAC & Fire/Smoke Dampers", "trade_bucket": "HVAC & Dampers", "total_citations": 261},
        ],
        "top_k_tags": [
            {"k_tag": "K-0353", "title": "Sprinkler System - Maintenance and Testing", "trade_bucket": "Sprinkler & Suppression", "total_citations": 798},
            {"k_tag": "K-0521", "title": "HVAC & Fire/Smoke Dampers", "trade_bucket": "HVAC & Dampers", "total_citations": 261},
        ],
    },
    mcp.ENDPOINTS["northeast_special_process"]: {
        "dataset_id": "spellhaus-northeast-special-process-index-2026-12",
        "corridor_summary": {"verified_facilities": 35, "pe_backed_share_pct": 31.4},
        "by_state": [
            {"state": "CT", "verified_facilities": 9, "pe_backed_share_pct": 55.6},
            {"state": "PA", "verified_facilities": 8, "independent_share_pct": 87.5},
        ],
    },
    mcp.ENDPOINTS["special_process_density"]: {
        "dataset_id": "spellhaus-special-process-density-2026-12",
        "by_state": [
            {"state": "CT", "naics": "332813", "establishments": 64},
            {"state": "PA", "naics": "332813", "establishments": 112},
        ],
    },
    mcp.ENDPOINTS["bids_summary"]: {
        "dataset_name": "BidDeskPro Public Commercial Trade Bid Index",
        "totals": {"active_civilian_bids": 41, "expiring_pm_renewals_12mo": 84},
        "by_trade": [
            {"naics": "238220", "slug": "hvac", "active_bids": 17},
            {"naics": "238210", "slug": "electrical", "active_bids": 9},
        ],
        "by_state": [
            {"state": "TX", "active_bids": 14},
            {"state": "FL", "active_bids": 0, "expiring_pm_renewals": 18},
        ],
    },
    mcp.ENDPOINTS["civilian_pm_renewals"]: {
        "dataset_id": "spellhaus-civilian-pm-renewals-10-state-2026-12",
        "top_civilian_agencies": [
            {"agency": "Department of Veterans Affairs", "contract_count": 456, "total_obligated_usd": 471604684.0},
            {"agency": "General Services Administration", "contract_count": 80, "total_obligated_usd": 48462100.0},
        ],
        "by_state": {
            "TX": {"state": "TX", "expiring_contract_count": 157, "total_obligated_usd": 145996000.0},
            "FL": {"state": "FL", "expiring_contract_count": 113, "total_obligated_usd": 98400000.0},
        },
        "by_naics": {
            "238220": {
                "naics": "238220",
                "official_title": "Plumbing, Heating, and Air-Conditioning Contractors",
                "trade_label": "HVAC / Mechanical",
                "expiring_contract_count": 360,
                "by_state": {
                    "TX": {"contract_count": 69, "total_obligated_usd": 61570000.0},
                    "FL": {"contract_count": 32, "total_obligated_usd": 20100000.0},
                },
            },
            "561720": {
                "naics": "561720",
                "official_title": "Janitorial Services",
                "trade_label": "Janitorial & Facilities",
                "expiring_contract_count": 395,
                "by_state": {
                    "TX": {"contract_count": 61, "total_obligated_usd": 51330000.0},
                    "FL": {"contract_count": 67, "total_obligated_usd": 66910000.0},
                },
            },
        },
    },
    mcp.ENDPOINTS["diligence_benchmarks"]: {
        "dataset_id": "smb-diligence-benchmarks-2026-12",
        "sba_7a_underwriting_rules": {"minimum_dscr_floor": 1.25},
        "failure_modes": [
            {"id": "FM-05", "name": "Fake Owner Add-Back", "category": "Labor & Transition", "primary_trades": ["HVAC", "Plumbing"]},
            {"id": "FM-10", "name": "Unbooked Deferred Revenue", "category": "Working Capital & Liabilities", "primary_trades": ["HVAC"]},
        ],
    },
    mcp.ENDPOINTS["sba_7a_benchmarks"]: {
        "dataset_id": "spellhaus-sba-7a-chargeoff-benchmarks-2026-12",
        "by_naics": [
            {"naics_code": "238220", "naics_title": "Plumbing, Heating, and Air-Conditioning Contractors", "resolved_chargeoff_rate_pct": 7.44},
            {"naics_code": "332710", "naics_title": "Machine Shops", "resolved_chargeoff_rate_pct": 5.48},
        ],
        "related_paid_desks": [
            {"name": "Bare Margin Research", "url": "https://baremargin.com/"},
        ],
    },
    mcp.ENDPOINTS["epa_echo_compliance"]: {
        "dataset_id": "spellhaus-epa-echo-trade-compliance-2026-12",
        "naics_benchmarks": [
            {"naics": "332813", "title": "Electroplating & Metal Finishing", "total_facilities": 6548},
            {"naics": "812320", "title": "Drycleaning & Laundry", "total_facilities": 15406},
        ],
        "top_states_by_trade": {
            "332813_electroplating_metal_finishing": [
                {"state": "CA", "total_facilities": 1165},
                {"state": "TX", "total_facilities": 349},
            ],
            "812320_drycleaning_laundry": [
                {"state": "NY", "total_facilities": 2397},
                {"state": "TX", "total_facilities": 412},
            ],
        },
        "related_paid_desks": [
            {"name": "Bare Margin Research", "url": "https://baremargin.com/"},
        ],
    },
    mcp.ENDPOINTS["osha_trade_citations"]: {
        "dataset_id": "spellhaus-osha-trade-citations-2026-12",
        "trade_benchmarks": [
            {
                "naics": "238220",
                "title": "Plumbing, Heating, and Air-Conditioning Contractors",
                "inspections": 3291,
                "top_5_states": [
                    {"state": "TX", "inspections": 284},
                    {"state": "CA", "inspections": 210},
                ],
            },
            {
                "naics": "238210",
                "title": "Electrical Contractors",
                "inspections": 3780,
                "top_5_states": [
                    {"state": "FL", "inspections": 195},
                    {"state": "TX", "inspections": 180},
                ],
            },
        ],
        "related_paid_desks": [
            {"name": "Bare Margin Research", "url": "https://baremargin.com/"},
        ],
    },
}


def fake_fetcher(url: str, timeout: int) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if url in FIXTURES:
        return FIXTURES[url], None
    return None, "HTTP 404: Not Found"


class TestSpellhausMCP(unittest.TestCase):
    def setUp(self) -> None:
        self.server = mcp.SpellhausMCPServer(timeout=5, cache_ttl=60, fetcher=fake_fetcher)

    def test_tool_definitions_schema(self) -> None:
        self.assertEqual(len(mcp.TOOL_DEFINITIONS), 6)
        seen_names = set()
        for tool in mcp.TOOL_DEFINITIONS:
            name = tool["name"]
            self.assertNotIn(name, seen_names)
            seen_names.add(name)
            self.assertIn("description", tool)
            self.assertIn("inputSchema", tool)
            schema = tool["inputSchema"]
            self.assertEqual(schema["type"], "object")
            self.assertIn("properties", schema)
            self.assertFalse(schema.get("additionalProperties", True))
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertIn(name, mcp.UPGRADE_CATALOG)

    def test_all_nine_endpoints_referenced(self) -> None:
        self.assertEqual(len(mcp.ENDPOINTS), 9)
        referenced = set()
        for tool in mcp.TOOL_DEFINITIONS:
            res = self.server.call_tool(tool["name"], {})
            referenced.update(res["sources"])
        self.assertEqual(referenced, set(mcp.ENDPOINTS.values()))

    def test_jsonrpc_handshake_and_tools_list(self) -> None:
        init_resp = self.server.handle_jsonrpc(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}
        )
        self.assertIsNotNone(init_resp)
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], mcp.SERVER_NAME)

        notif_resp = self.server.handle_jsonrpc(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        )
        self.assertIsNone(notif_resp)

        list_resp = self.server.handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_resp is not None
        self.assertEqual(len(list_resp["result"]["tools"]), 6)

    def test_every_tool_returns_data_and_upgrade(self) -> None:
        for tool in mcp.TOOL_DEFINITIONS:
            name = tool["name"]
            resp = self.server.handle_jsonrpc(
                {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": name, "arguments": {}}}
            )
            assert resp is not None
            result = resp["result"]
            self.assertFalse(result["isError"])
            self.assertEqual(result["content"][0]["type"], "text")
            parsed = json.loads(result["content"][0]["text"])
            self.assertEqual(parsed, result["structuredContent"])
            self.assertEqual(parsed["tool"], name)
            self.assertIn("fetched_at_utc", parsed)
            self.assertIn("data", parsed)
            self.assertIn("_upgrade", parsed)
            upgrade = parsed["_upgrade"]
            for required_key in ("desk", "what_is_paid", "pricing", "direct_url", "contact_email"):
                self.assertIn(required_key, upgrade)
                self.assertTrue(upgrade[required_key])
            self.assertTrue(upgrade["direct_url"].startswith("https://"))

    def test_tool_filters(self) -> None:
        # 1. CMS K-Tags filters by_state, top_k_tags, AND core_five_contractor_k_tags
        ktags = self.server.call_tool("get_cms_fire_safety_ktags", {"state": "TX", "k_tag": "K-0353"})
        self.assertEqual(list(ktags["data"]["by_state"].keys()), ["TX"])
        self.assertEqual(len(ktags["data"]["top_k_tags"]), 1)
        self.assertEqual(ktags["data"]["top_k_tags"][0]["k_tag"], "K-0353")
        self.assertEqual(len(ktags["data"]["core_five_contractor_k_tags"]), 1)
        self.assertEqual(ktags["data"]["core_five_contractor_k_tags"][0]["k_tag"], "K-0353")

        ktags_bucket = self.server.call_tool("get_cms_fire_safety_ktags", {"trade_bucket": "hvac"})
        self.assertEqual(len(ktags_bucket["data"]["core_five_contractor_k_tags"]), 1)
        self.assertEqual(ktags_bucket["data"]["core_five_contractor_k_tags"][0]["k_tag"], "K-0521")

        # 2. Bare Margin diligence benchmarks
        diligence = self.server.call_tool("get_smb_diligence_benchmarks", {"failure_mode_id": "FM-05"})
        self.assertEqual(len(diligence["data"]["failure_modes"]), 1)
        self.assertEqual(diligence["data"]["failure_modes"][0]["id"], "FM-05")

        # 3. BidDeskPro active bids and dict-shaped civilian_pm_renewals without wiping top_civilian_agencies
        bids = self.server.call_tool("get_civilian_trade_bids", {"view": "active_bids", "state": "TX", "trade": "hvac"})
        self.assertEqual(len(bids["data"]["active_bids_summary"]["by_state"]), 1)
        self.assertEqual(len(bids["data"]["active_bids_summary"]["by_trade"]), 1)
        self.assertNotIn("civilian_pm_renewals", bids["data"])

        pm = self.server.call_tool("get_civilian_trade_bids", {"view": "pm_renewals", "state": "TX", "trade": "hvac"})
        pm_data = pm["data"]["civilian_pm_renewals"]
        self.assertEqual(list(pm_data["by_state"].keys()), ["TX"])
        self.assertEqual(list(pm_data["by_naics"].keys()), ["238220"])
        self.assertEqual(list(pm_data["by_naics"]["238220"]["by_state"].keys()), ["TX"])
        self.assertEqual(len(pm_data["top_civilian_agencies"]), 2)

        # 4. SBA 7(a) schema excludes unsupported state param and preserves related_paid_desks
        sba_def = next(t for t in mcp.TOOL_DEFINITIONS if t["name"] == "get_sba_7a_chargeoff_benchmarks")
        self.assertNotIn("state", sba_def["inputSchema"]["properties"])
        sba = self.server.call_tool("get_sba_7a_chargeoff_benchmarks", {"naics": "238220"})
        self.assertEqual(len(sba["data"]["by_naics"]), 1)
        self.assertEqual(len(sba["data"]["related_paid_desks"]), 1)

        # 5. EPA ECHO filters top_states_by_trade[*] lists by state and naics_benchmarks by naics
        epa = self.server.call_tool("get_industrial_compliance_benchmarks", {"source": "epa_echo", "state": "TX", "naics": "332813"})
        self.assertNotIn("osha_citations", epa["data"])
        epa_data = epa["data"]["epa_echo"]
        self.assertEqual(len(epa_data["naics_benchmarks"]), 1)
        self.assertEqual(epa_data["naics_benchmarks"][0]["naics"], "332813")
        self.assertEqual(
            [r["state"] for r in epa_data["top_states_by_trade"]["332813_electroplating_metal_finishing"]],
            ["TX"],
        )
        self.assertEqual(
            [r["state"] for r in epa_data["top_states_by_trade"]["812320_drycleaning_laundry"]],
            ["TX"],
        )
        self.assertEqual(len(epa_data["related_paid_desks"]), 1)

        # 6. OSHA filters trade_benchmarks[*].top_5_states by state and trade_benchmarks by naics
        osha = self.server.call_tool("get_industrial_compliance_benchmarks", {"source": "osha", "state": "TX", "naics": "238220"})
        self.assertNotIn("epa_echo", osha["data"])
        osha_data = osha["data"]["osha_citations"]
        self.assertEqual(len(osha_data["trade_benchmarks"]), 1)
        self.assertEqual(osha_data["trade_benchmarks"][0]["naics"], "238220")
        self.assertEqual([s["state"] for s in osha_data["trade_benchmarks"][0]["top_5_states"]], ["TX"])
        self.assertEqual(len(osha_data["related_paid_desks"]), 1)

    def test_graceful_unavailable_endpoint_still_includes_upgrade(self) -> None:
        def failing_fetcher(url: str, timeout: int) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
            return None, "HTTP 503: Service Unavailable"

        server = mcp.SpellhausMCPServer(timeout=5, cache_ttl=0, fetcher=failing_fetcher)
        out = server.call_tool("get_sba_7a_chargeoff_benchmarks", {})
        self.assertEqual(out["data"]["status"], "unavailable")
        self.assertIn("_upgrade", out)
        self.assertEqual(out["_upgrade"]["direct_url"], "https://baremargin.com/")

    def test_invalid_tool_and_enum_errors(self) -> None:
        resp = self.server.handle_jsonrpc(
            {"jsonrpc": "2.0", "id": 99, "method": "tools/call", "params": {"name": "nonexistent_tool"}}
        )
        assert resp is not None
        self.assertEqual(resp["error"]["code"], -32602)

        bad_view = self.server.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 100,
                "method": "tools/call",
                "params": {"name": "get_special_process_capacity", "arguments": {"view": "invalid"}},
            }
        )
        assert bad_view is not None
        self.assertEqual(bad_view["error"]["code"], -32602)


if __name__ == "__main__":
    unittest.main()
