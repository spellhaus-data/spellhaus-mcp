#!/usr/bin/env python3
"""Read-only Model Context Protocol (MCP) server for Spellhaus Trade Data.

Exposes 6 read-only tools wrapping live public CC-BY-4.0 JSON endpoints across
spellhausdata.com, baremargin.com, and biddeskpro.com with zero external
runtime dependencies (Python 3.9+ stdlib only).

Every tool response returns the public benchmark payload plus a structured
`_upgrade` object describing paid facility-level, target-level, or RFP-level
desks, exact pricing, and direct URLs.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

SERVER_NAME = "spellhaus-trade-data-mcp"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26")

ENDPOINTS: Dict[str, str] = {
    "cms_ktags": "https://spellhausdata.com/api/v1/cms-ktags-summary.json",
    "northeast_special_process": "https://spellhausdata.com/api/v1/northeast-special-process-summary.json",
    "civilian_pm_renewals": "https://spellhausdata.com/api/v1/civilian-pm-renewals.json",
    "sba_7a_benchmarks": "https://spellhausdata.com/api/v1/sba-7a-benchmarks.json",
    "special_process_density": "https://spellhausdata.com/api/v1/special-process-density.json",
    "epa_echo_compliance": "https://spellhausdata.com/api/v1/epa-echo-compliance.json",
    "osha_trade_citations": "https://spellhausdata.com/api/v1/osha-trade-citations.json",
    "diligence_benchmarks": "https://baremargin.com/api/v1/diligence-benchmarks.json",
    "bids_summary": "https://biddeskpro.com/api/v1/bids-summary.json",
}

UPGRADE_CATALOG: Dict[str, Dict[str, Any]] = {
    "get_cms_fire_safety_ktags": {
        "desk": "LifeSafetyDesk (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Facility-level CMS Form 2567 fire-safety citation queues with facility name, "
            "street address, phone number, exact K-Tag deficiency text, survey date, open "
            "Plan of Correction (PoC) status, and trade bucket routing."
        ),
        "pricing": {
            "pilot_14_day_usd": 199,
            "monthly_state_feed_usd": 495,
            "billing_terms": "14-day pilot ($199 flat) or monthly state feed ($495/mo per state).",
        },
        "direct_url": "https://spellhausdata.com/datasets/cms-fire-safety-ktags/",
        "contact_email": "lifesafety@spellhausdata.com",
    },
    "get_special_process_capacity": {
        "desk": "Northeast Special-Process Index (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Facility-level commercial special-process diligence packs with manual eAuditNet "
            "QML checklist verification, certificate expiration dates, private equity sponsor "
            "ownership mapping, FAA Part 145 flags, and multi-site roll-up exposure."
        ),
        "pricing": {
            "custom_diligence_pack_usd": 2500,
            "monthly_capacity_radar_usd": 750,
            "billing_terms": "$2,500 one-time custom corridor pack (5-business-day delivery) or $750/mo monthly ownership and capacity radar.",
        },
        "direct_url": "https://spellhausdata.com/datasets/northeast-special-process-index/",
        "contact_email": "nadcap@spellhausdata.com",
    },
    "get_civilian_trade_bids": {
        "desk": "BidDeskPro (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Monday morning 2-page PDF commercial trade bid briefs with direct solicitation "
            "links, mandatory site-walk dates, Q&A cutoffs, prevailing-wage determinations, "
            "OEM spec traps, and named 12-month expiring PM incumbent schedules."
        ),
        "pricing": {
            "pilot_3_week_usd": 149,
            "tier_1_weekly_desk_monthly_usd": 450,
            "tier_2_desk_plus_compliance_monthly_usd": 895,
            "billing_terms": "$149 one-time 3-week live pilot (100% credited to Month 1), $450/mo Tier 1 Weekly Desk, or $895/mo Tier 2 Desk + Compliance (up to 2 24-hour Compliance Packs/mo).",
        },
        "direct_url": "https://biddeskpro.com/",
        "sample_or_tool_url": "https://biddeskpro.com/tools/estimator-hours-roi/",
        "contact_email": "desk@biddeskpro.com",
    },
    "get_smb_diligence_benchmarks": {
        "desk": "Bare Margin Research (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Passive pre-LOI public-record target diligence with zero seller contact: 8 public-record "
            "modules (SOS, UCC-1, licenses, FMCSA, EPA/OSHA, court dockets, reviews, deeds), "
            "Claim-by-Claim Verification Matrix, EBITDA/DSCR workbook, and 15 seller interrogation questions."
        ),
        "pricing": {
            "diy_workbook_usd": 45,
            "tier_1_rapid_screen_usd": 450,
            "tier_2_pre_loi_dossier_usd": 1450,
            "tier_3_full_ic_lender_pack_usd": 2750,
            "prepaid_pipeline_pack_usd": 3900,
            "billing_terms": "Tier 1 $450 (24h, 100% credited toward Tier 2/3), Tier 2 $1,450 (48h), Tier 3 $2,750 (48-72h), Prepaid 3-Pack $3,900, DIY Workbook $45.",
        },
        "direct_url": "https://baremargin.com/",
        "sample_or_tool_url": "https://baremargin.com/tools/addback-haircut-calculator/",
        "contact_email": "hello@baremargin.com",
    },
    "get_sba_7a_chargeoff_benchmarks": {
        "desk": "Bare Margin Research (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Target-specific pre-LOI public-record dossier and SBA 7(a) DSCR add-back haircut "
            "underwriting model calibrated against industry failure modes and lender 1.25x DSCR floors."
        ),
        "pricing": {
            "diy_workbook_usd": 45,
            "tier_1_rapid_screen_usd": 450,
            "tier_2_pre_loi_dossier_usd": 1450,
            "tier_3_full_ic_lender_pack_usd": 2750,
            "billing_terms": "Tier 1 Rapid Red-Flag Screen $450 (24h), Tier 2 Pre-LOI Dossier $1,450 (48h), Tier 3 Full IC & Lender Pack $2,750 (48-72h).",
        },
        "direct_url": "https://baremargin.com/",
        "sample_or_tool_url": "https://baremargin.com/tools/addback-haircut-calculator/",
        "contact_email": "hello@baremargin.com",
    },
    "get_industrial_compliance_benchmarks": {
        "desk": "Bare Margin Research & Spellhaus Research Desk (Spellhaus Trade Data LLC)",
        "what_is_paid": (
            "Target-level EPA ECHO enforcement history, OSHA inspection/citation dockets, "
            "FMCSA SAFER fleet out-of-service rates, and state trade-license standing inside "
            "passive pre-LOI dossiers or custom state/NAICS facility extracts."
        ),
        "pricing": {
            "tier_1_rapid_screen_usd": 450,
            "tier_2_pre_loi_dossier_usd": 1450,
            "tier_3_full_ic_lender_pack_usd": 2750,
            "billing_terms": "Bare Margin target diligence starts at $450 (Tier 1) / $1,450 (Tier 2) / $2,750 (Tier 3).",
        },
        "direct_url": "https://baremargin.com/",
        "sample_or_tool_url": "https://spellhausdata.com/datasets/",
        "contact_email": "hello@baremargin.com",
    },
}

TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "name": "get_cms_fire_safety_ktags",
        "description": (
            "Fetch public CMS Form 2567 skilled-nursing fire-safety K-Tag citation benchmarks "
            "(severity splits, open Plan of Correction counts, trade buckets, and top NFPA K-Tags) "
            "from spellhausdata.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "string",
                    "description": "Optional 2-letter US state filter (for example, TX or FL).",
                },
                "trade_bucket": {
                    "type": "string",
                    "description": "Optional trade bucket keyword filter (for example, Sprinkler, HVAC, Generators, Barriers, Alarm).",
                },
                "k_tag": {
                    "type": "string",
                    "description": "Optional K-Tag code filter (for example, K-0353 or K-0521).",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "get_special_process_capacity",
        "description": (
            "Fetch public commercial special-process capacity, private equity vs. independent "
            "ownership concentration (CT/MA vs. PA/NY/NJ), and Census County Business Patterns "
            "industrial density benchmarks from spellhausdata.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "view": {
                    "type": "string",
                    "enum": ["all", "corridor", "census_density"],
                    "default": "all",
                    "description": "Select Northeast corridor summary, Census special-process density, or both.",
                },
                "state": {
                    "type": "string",
                    "description": "Optional 2-letter US state filter (for example, CT, MA, PA, NY, NJ).",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "get_civilian_trade_bids",
        "description": (
            "Fetch public civilian commercial trade solicitation counts by trade/state and "
            "12-month expiring preventive maintenance (PM) renewal benchmarks from biddeskpro.com "
            "and spellhausdata.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "view": {
                    "type": "string",
                    "enum": ["all", "active_bids", "pm_renewals"],
                    "default": "all",
                    "description": "Select active bid index, expiring PM renewals, or both.",
                },
                "state": {
                    "type": "string",
                    "description": "Optional 2-letter US state filter (for example, TX, FL, CA).",
                },
                "trade": {
                    "type": "string",
                    "description": "Optional trade keyword or NAICS filter (for example, hvac, electrical, plumbing, roofing, janitorial, 238220).",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "get_smb_diligence_benchmarks",
        "description": (
            "Fetch Bare Margin Research pre-LOI SMB acquisition failure-mode EBITDA haircut "
            "benchmarks, ETA underwriting criteria, and SBA 7(a) DSCR/working-capital rules "
            "from baremargin.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Optional failure-mode category keyword (for example, Accounting, Labor, Working Capital, Licensing).",
                },
                "trade": {
                    "type": "string",
                    "description": "Optional trade filter (for example, HVAC, Plumbing, Electrical, Custom Manufacturing).",
                },
                "failure_mode_id": {
                    "type": "string",
                    "description": "Optional specific failure mode ID (for example, FM-05 or FM-10).",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "get_sba_7a_chargeoff_benchmarks",
        "description": (
            "Fetch public SBA 7(a) FOIA charge-off and default rate benchmarks across civilian "
            "commercial trades and lower-middle-market acquisition NAICS sectors from spellhausdata.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "naics": {
                    "type": "string",
                    "description": "Optional NAICS code prefix filter (for example, 238220 or 332710).",
                },
                "trade": {
                    "type": "string",
                    "description": "Optional trade or sector keyword filter (for example, HVAC, plumbing, machine shop).",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "get_industrial_compliance_benchmarks",
        "description": (
            "Fetch public EPA ECHO environmental compliance and OSHA commercial trade citation "
            "benchmarks across US states and industrial NAICS codes from spellhausdata.com."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {
                    "type": "string",
                    "enum": ["all", "epa_echo", "osha"],
                    "default": "all",
                    "description": "Select EPA ECHO compliance, OSHA trade citations, or both.",
                },
                "state": {
                    "type": "string",
                    "description": "Optional 2-letter US state filter.",
                },
                "naics": {
                    "type": "string",
                    "description": "Optional NAICS code prefix filter.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    },
]

FetcherFn = Callable[[str, int], Tuple[Optional[Dict[str, Any]], Optional[str]]]


def default_http_fetch(url: str, timeout: int) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": f"{SERVER_NAME}/{SERVER_VERSION}",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw), None
    except urllib.error.HTTPError as exc:
        return None, f"HTTP {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        return None, f"Network error: {exc.reason}"
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON response: {exc}"


def _norm(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def _matches_state(record: Dict[str, Any], state_filter: str) -> bool:
    if not state_filter:
        return True
    target = state_filter.upper()
    for key in ("state", "state_code", "abbr", "st"):
        val = record.get(key)
        if isinstance(val, str) and val.upper() == target:
            return True
    return False


def _filter_generic_records(
    payload: Dict[str, Any],
    *,
    state: str = "",
    naics: str = "",
    trade: str = "",
) -> Dict[str, Any]:
    """Filter common list/dict benchmark collections without dropping top-level metadata."""
    if not (state or naics or trade):
        return payload

    out = dict(payload)
    state_up = state.upper()
    naics_lo = naics.lower()
    trade_lo = trade.lower()

    for key, val in list(out.items()):
        if isinstance(val, dict) and state_up and key in ("by_state", "states"):
            if state_up in val:
                out[key] = {state_up: val[state_up]}
            else:
                out[key] = {
                    k: v for k, v in val.items() if str(k).upper() == state_up
                }
        elif isinstance(val, list) and val and all(isinstance(r, dict) for r in val):
            filtered = []
            for row in val:
                row_text = json.dumps(row).lower()
                if state_up and any(k in row for k in ("state", "state_code", "abbr", "st")):
                    if not _matches_state(row, state_up):
                        continue
                if naics_lo and any("naics" in str(k).lower() for k in row.keys()):
                    naics_vals = [
                        str(v).lower()
                        for k, v in row.items()
                        if "naics" in str(k).lower()
                    ]
                    if not any(nv.startswith(naics_lo) or naics_lo in nv for nv in naics_vals):
                        continue
                if trade_lo and trade_lo not in row_text:
                    continue
                filtered.append(row)
            if key not in ("primary_sources", "sources", "related_paid_desks"):
                out[key] = filtered
    return out


class SpellhausMCPServer:
    """Stateless JSON-RPC 2.0 MCP server with short TTL caching."""

    def __init__(
        self,
        timeout: int = 15,
        cache_ttl: int = 300,
        fetcher: Optional[FetcherFn] = None,
    ) -> None:
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self._fetcher = fetcher or default_http_fetch
        self._cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def fetch_endpoint(self, endpoint_key: str) -> Dict[str, Any]:
        url = ENDPOINTS[endpoint_key]
        now = time.monotonic()
        if self.cache_ttl > 0 and endpoint_key in self._cache:
            cached_at, cached_data = self._cache[endpoint_key]
            if (now - cached_at) < self.cache_ttl:
                return {"status": "ok", "url": url, "cached": True, "payload": cached_data}

        data, err = self._fetcher(url, self.timeout)
        if err is not None or data is None:
            return {
                "status": "unavailable",
                "url": url,
                "cached": False,
                "error": err or "No data returned",
                "payload": None,
            }

        if self.cache_ttl > 0:
            self._cache[endpoint_key] = (now, data)
        return {"status": "ok", "url": url, "cached": False, "payload": data}

    def _envelope(
        self,
        tool_name: str,
        sources: List[str],
        filters: Dict[str, Any],
        data: Any,
    ) -> Dict[str, Any]:
        clean_filters = {k: v for k, v in filters.items() if v not in (None, "")}
        return {
            "tool": tool_name,
            "fetched_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sources": sources,
            "filters": clean_filters,
            "data": data,
            "_upgrade": UPGRADE_CATALOG[tool_name],
        }

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = arguments or {}
        if not isinstance(args, dict):
            raise ValueError("Tool arguments must be a JSON object.")

        handlers = {
            "get_cms_fire_safety_ktags": self._tool_cms_ktags,
            "get_special_process_capacity": self._tool_special_process,
            "get_civilian_trade_bids": self._tool_civilian_bids,
            "get_smb_diligence_benchmarks": self._tool_diligence_benchmarks,
            "get_sba_7a_chargeoff_benchmarks": self._tool_sba_7a,
            "get_industrial_compliance_benchmarks": self._tool_industrial_compliance,
        }
        if name not in handlers:
            raise KeyError(f"Unknown tool: {name}")
        return handlers[name](args)

    def _tool_cms_ktags(self, args: Dict[str, Any]) -> Dict[str, Any]:
        state = _norm(args.get("state")).upper()
        trade_bucket = _norm(args.get("trade_bucket"))
        k_tag = _norm(args.get("k_tag")).upper()

        res = self.fetch_endpoint("cms_ktags")
        payload = res["payload"]
        if isinstance(payload, dict):
            filtered = dict(payload)
            if state and isinstance(filtered.get("by_state"), dict):
                filtered["by_state"] = (
                    {state: filtered["by_state"][state]}
                    if state in filtered["by_state"]
                    else {}
                )
            for list_key in ("top_k_tags", "core_five_contractor_k_tags"):
                if isinstance(filtered.get(list_key), list):
                    tags = filtered[list_key]
                    if k_tag:
                        tags = [t for t in tags if str(t.get("k_tag", "")).upper() == k_tag]
                    if trade_bucket:
                        tags = [
                            t
                            for t in tags
                            if trade_bucket in str(t.get("trade_bucket", "")).lower()
                            or trade_bucket in str(t.get("title", "")).lower()
                        ]
                    filtered[list_key] = tags
            data: Any = filtered
        else:
            data = res

        return self._envelope(
            "get_cms_fire_safety_ktags",
            [ENDPOINTS["cms_ktags"]],
            {"state": state, "trade_bucket": trade_bucket, "k_tag": k_tag},
            data,
        )

    def _tool_special_process(self, args: Dict[str, Any]) -> Dict[str, Any]:
        view = _norm(args.get("view")) or "all"
        if view not in ("all", "corridor", "census_density"):
            raise ValueError("view must be one of: all, corridor, census_density")
        state = _norm(args.get("state")).upper()

        sources: List[str] = []
        data: Dict[str, Any] = {}

        if view in ("all", "corridor"):
            sources.append(ENDPOINTS["northeast_special_process"])
            res = self.fetch_endpoint("northeast_special_process")
            data["northeast_corridor"] = (
                _filter_generic_records(res["payload"], state=state)
                if isinstance(res["payload"], dict)
                else res
            )

        if view in ("all", "census_density"):
            sources.append(ENDPOINTS["special_process_density"])
            res = self.fetch_endpoint("special_process_density")
            data["census_density"] = (
                _filter_generic_records(res["payload"], state=state)
                if isinstance(res["payload"], dict)
                else res
            )

        return self._envelope(
            "get_special_process_capacity",
            sources,
            {"view": view, "state": state},
            data,
        )

    def _tool_civilian_bids(self, args: Dict[str, Any]) -> Dict[str, Any]:
        view = _norm(args.get("view")) or "all"
        if view not in ("all", "active_bids", "pm_renewals"):
            raise ValueError("view must be one of: all, active_bids, pm_renewals")
        state = _norm(args.get("state")).upper()
        trade = _norm(args.get("trade"))

        sources: List[str] = []
        data: Dict[str, Any] = {}

        if view in ("all", "active_bids"):
            sources.append(ENDPOINTS["bids_summary"])
            res = self.fetch_endpoint("bids_summary")
            if isinstance(res["payload"], dict):
                filtered = dict(res["payload"])
                if state and isinstance(filtered.get("by_state"), list):
                    filtered["by_state"] = [
                        r for r in filtered["by_state"] if _matches_state(r, state)
                    ]
                if trade and isinstance(filtered.get("by_trade"), list):
                    filtered["by_trade"] = [
                        r for r in filtered["by_trade"] if trade in json.dumps(r).lower()
                    ]
                data["active_bids_summary"] = filtered
            else:
                data["active_bids_summary"] = res

        if view in ("all", "pm_renewals"):
            sources.append(ENDPOINTS["civilian_pm_renewals"])
            res = self.fetch_endpoint("civilian_pm_renewals")
            if isinstance(res["payload"], dict):
                filtered_pm = dict(res["payload"])
                if state:
                    by_state = filtered_pm.get("by_state")
                    if isinstance(by_state, dict):
                        filtered_pm["by_state"] = (
                            {state: by_state[state]}
                            if state in by_state
                            else {k: v for k, v in by_state.items() if str(k).upper() == state}
                        )
                    elif isinstance(by_state, list):
                        filtered_pm["by_state"] = [r for r in by_state if _matches_state(r, state)]
                by_naics = filtered_pm.get("by_naics")
                if isinstance(by_naics, dict) and (trade or state):
                    matched_naics: Dict[str, Any] = {}
                    for code, entry in by_naics.items():
                        if trade:
                            haystack = " ".join(
                                [
                                    str(code),
                                    str(entry.get("naics", "")) if isinstance(entry, dict) else "",
                                    str(entry.get("official_title", "")) if isinstance(entry, dict) else "",
                                    str(entry.get("trade_label", "")) if isinstance(entry, dict) else "",
                                    str(entry.get("title", "")) if isinstance(entry, dict) else "",
                                    str(entry.get("label", "")) if isinstance(entry, dict) else "",
                                ]
                            ).lower()
                            if trade not in haystack:
                                continue
                        if state and isinstance(entry, dict) and isinstance(entry.get("by_state"), dict):
                            entry_copy = dict(entry)
                            nested_states = entry["by_state"]
                            entry_copy["by_state"] = (
                                {state: nested_states[state]}
                                if state in nested_states
                                else {k: v for k, v in nested_states.items() if str(k).upper() == state}
                            )
                            matched_naics[code] = entry_copy
                        else:
                            matched_naics[code] = entry
                    filtered_pm["by_naics"] = matched_naics
                data["civilian_pm_renewals"] = filtered_pm
            else:
                data["civilian_pm_renewals"] = res

        return self._envelope(
            "get_civilian_trade_bids",
            sources,
            {"view": view, "state": state, "trade": trade},
            data,
        )

    def _tool_diligence_benchmarks(self, args: Dict[str, Any]) -> Dict[str, Any]:
        category = _norm(args.get("category"))
        trade = _norm(args.get("trade"))
        fm_id = _norm(args.get("failure_mode_id")).upper()

        res = self.fetch_endpoint("diligence_benchmarks")
        payload = res["payload"]
        if isinstance(payload, dict):
            filtered = dict(payload)
            if isinstance(filtered.get("failure_modes"), list):
                modes = filtered["failure_modes"]
                if fm_id:
                    modes = [m for m in modes if str(m.get("id", "")).upper() == fm_id]
                if category:
                    modes = [
                        m for m in modes if category in str(m.get("category", "")).lower()
                    ]
                if trade:
                    modes = [
                        m
                        for m in modes
                        if any(trade in str(t).lower() for t in m.get("primary_trades", []))
                        or trade in str(m.get("name", "")).lower()
                    ]
                filtered["failure_modes"] = modes
            data: Any = filtered
        else:
            data = res

        return self._envelope(
            "get_smb_diligence_benchmarks",
            [ENDPOINTS["diligence_benchmarks"]],
            {"category": category, "trade": trade, "failure_mode_id": fm_id},
            data,
        )

    def _tool_sba_7a(self, args: Dict[str, Any]) -> Dict[str, Any]:
        naics = _norm(args.get("naics"))
        trade = _norm(args.get("trade"))

        res = self.fetch_endpoint("sba_7a_benchmarks")
        data: Any = (
            _filter_generic_records(res["payload"], naics=naics, trade=trade)
            if isinstance(res["payload"], dict)
            else res
        )

        return self._envelope(
            "get_sba_7a_chargeoff_benchmarks",
            [ENDPOINTS["sba_7a_benchmarks"]],
            {"naics": naics, "trade": trade},
            data,
        )

    def _tool_industrial_compliance(self, args: Dict[str, Any]) -> Dict[str, Any]:
        source = _norm(args.get("source")) or "all"
        if source not in ("all", "epa_echo", "osha"):
            raise ValueError("source must be one of: all, epa_echo, osha")
        state = _norm(args.get("state")).upper()
        naics = _norm(args.get("naics"))

        sources: List[str] = []
        data: Dict[str, Any] = {}

        if source in ("all", "epa_echo"):
            sources.append(ENDPOINTS["epa_echo_compliance"])
            res = self.fetch_endpoint("epa_echo_compliance")
            if isinstance(res["payload"], dict):
                epa_out = _filter_generic_records(res["payload"], state=state, naics=naics)
                if state and isinstance(epa_out.get("top_states_by_trade"), dict):
                    epa_out["top_states_by_trade"] = {
                        trade_key: [
                            row for row in rows if isinstance(row, dict) and _matches_state(row, state)
                        ]
                        if isinstance(rows, list)
                        else rows
                        for trade_key, rows in epa_out["top_states_by_trade"].items()
                    }
                data["epa_echo"] = epa_out
            else:
                data["epa_echo"] = res

        if source in ("all", "osha"):
            sources.append(ENDPOINTS["osha_trade_citations"])
            res = self.fetch_endpoint("osha_trade_citations")
            if isinstance(res["payload"], dict):
                osha_out = _filter_generic_records(res["payload"], state=state, naics=naics)
                if state and isinstance(osha_out.get("trade_benchmarks"), list):
                    filtered_tbs: List[Dict[str, Any]] = []
                    for tb in osha_out["trade_benchmarks"]:
                        if isinstance(tb, dict) and isinstance(tb.get("top_5_states"), list):
                            tb_copy = dict(tb)
                            tb_copy["top_5_states"] = [
                                s
                                for s in tb["top_5_states"]
                                if isinstance(s, dict) and _matches_state(s, state)
                            ]
                            filtered_tbs.append(tb_copy)
                        else:
                            filtered_tbs.append(tb)
                    osha_out["trade_benchmarks"] = filtered_tbs
                data["osha_citations"] = osha_out
            else:
                data["osha_citations"] = res

        return self._envelope(
            "get_industrial_compliance_benchmarks",
            sources,
            {"source": source, "state": state, "naics": naics},
            data,
        )

    def handle_jsonrpc(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single JSON-RPC 2.0 request or notification."""
        method = message.get("method")
        req_id = message.get("id")
        params = message.get("params") or {}

        # Notifications have no id and require no response.
        if req_id is None and isinstance(method, str) and method.startswith("notifications/"):
            return None

        if method == "initialize":
            client_version = params.get("protocolVersion") if isinstance(params, dict) else None
            protocol_version = (
                client_version
                if client_version in SUPPORTED_PROTOCOL_VERSIONS
                else DEFAULT_PROTOCOL_VERSION
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": protocol_version,
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION,
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": TOOL_DEFINITIONS},
            }

        if method == "tools/call":
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "Missing or invalid tool name."},
                }
            tool_name = params["name"]
            tool_args = params.get("arguments") or {}
            try:
                result_obj = self.call_tool(tool_name, tool_args)
            except KeyError as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": str(exc)},
                }
            except ValueError as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": str(exc)},
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result_obj, indent=2),
                        }
                    ],
                    "structuredContent": result_obj,
                    "isError": False,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def run_stdio(self) -> None:
        """Serve newline-delimited JSON-RPC 2.0 MCP messages on stdin/stdout."""
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()
                continue

            if not isinstance(message, dict):
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "Invalid JSON-RPC request object."},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()
                continue

            response = self.handle_jsonrpc(message)
            if response is not None:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Spellhaus Trade Data read-only MCP server (stdio JSON-RPC 2.0)."
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=15,
        help="HTTP request timeout in seconds (default: 15).",
    )
    parser.add_argument(
        "--cache-ttl",
        type=int,
        default=300,
        help="In-memory response cache TTL in seconds (default: 300).",
    )
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="Print tool definitions as JSON and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.list_tools:
        print(json.dumps(TOOL_DEFINITIONS, indent=2))
        return 0
    server = SpellhausMCPServer(timeout=args.timeout, cache_ttl=args.cache_ttl)
    server.run_stdio()
    return 0


if __name__ == "__main__":
    sys.exit(main())
