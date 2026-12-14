# Spellhaus Trade Data MCP Server

<!-- mcp-name: io.github.spellhaus-data/spellhaus-mcp -->

Read-only Model Context Protocol (MCP) server exposing public commercial trade, healthcare fire-safety, industrial special-process, SBA 7(a) charge-off, environmental/safety compliance, and SMB acquisition diligence JSON benchmarks published by [Spellhaus Trade Data LLC](https://spellhausdata.com/).

- **License:** MIT (code); CC-BY-4.0 (underlying public aggregate benchmark datasets)
- **Runtime:** Python 3.9+ standard library only (zero third-party pip dependencies)
- **Auth:** None required (wraps public, read-only JSON endpoints)

## Available Tools (6 Read-Only Tools, 9 Public JSON Endpoints)

| Tool | Public Endpoints Wrapped | Key Filters | Paid Upgrade Desk |
| --- | --- | --- | --- |
| `get_cms_fire_safety_ktags` | `spellhausdata.com/api/v1/cms-ktags-summary.json` | `state`, `trade_bucket`, `k_tag` | [LifeSafetyDesk](https://spellhausdata.com/datasets/cms-fire-safety-ktags/) ($199 14-day pilot / $495/mo per state) |
| `get_special_process_capacity` | `spellhausdata.com/api/v1/northeast-special-process-summary.json`, `spellhausdata.com/api/v1/special-process-density.json` | `view`, `state` | [Northeast Special-Process Index](https://spellhausdata.com/datasets/northeast-special-process-index/) ($2,500 pack / $750/mo radar) |
| `get_civilian_trade_bids` | `biddeskpro.com/api/v1/bids-summary.json`, `spellhausdata.com/api/v1/civilian-pm-renewals.json` | `view`, `state`, `trade` | [BidDeskPro](https://biddeskpro.com/) ($149 3-week pilot / $450/mo / $895/mo) |
| `get_smb_diligence_benchmarks` | `baremargin.com/api/v1/diligence-benchmarks.json` | `category`, `trade`, `failure_mode_id` | [Bare Margin Research](https://baremargin.com/) ($450 / $1,450 / $2,750) |
| `get_sba_7a_chargeoff_benchmarks` | `spellhausdata.com/api/v1/sba-7a-benchmarks.json` | `naics`, `trade` | [Bare Margin Research](https://baremargin.com/tools/addback-haircut-calculator/) ($450 / $1,450 / $2,750) |
| `get_industrial_compliance_benchmarks` | `spellhausdata.com/api/v1/epa-echo-compliance.json`, `spellhausdata.com/api/v1/osha-trade-citations.json` | `source`, `state`, `naics` | [Bare Margin Research](https://baremargin.com/) & [Spellhaus Research Desk](https://spellhausdata.com/datasets/) |

Every tool response returns the public aggregate benchmark payload alongside a structured `_upgrade` object detailing what facility-level, target-level, or solicitation-level records are delivered by the paid desk, exact pricing, and the live direct URL.

## Quick Start

### Run Directly with Python 3.9+

```bash
python3 spellhaus_mcp.py
```

List registered tool schemas without starting stdio mode:

```bash
python3 spellhaus_mcp.py --list-tools
```

### Claude Desktop / Cursor / VS Code MCP Configuration

Run directly from PyPI with `uvx` (recommended):

```json
{
  "mcpServers": {
    "spellhaus-trade-data": {
      "command": "uvx",
      "args": ["spellhaus-trade-data-mcp"]
    }
  }
}
```

Or run directly from GitHub (`spellhaus-data/spellhaus-mcp`):

```json
{
  "mcpServers": {
    "spellhaus-trade-data": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/spellhaus-data/spellhaus-mcp", "spellhaus-mcp"]
    }
  }
}
```

## Directory Listing Readiness

- **Smithery (`smithery.ai`):** Includes `smithery.yaml` and `Dockerfile`.
- **Glama (`glama.ai`) & MCP.so (`mcp.so`):** Standard PEP 621 `pyproject.toml`, MIT `LICENSE`, and read-only tool annotations (`readOnlyHint: true`).

## Running Unit Tests

```bash
python3 -m unittest test_spellhaus_mcp.py -v
```

## Publisher

Spellhaus Trade Data LLC, 30 N Gould St Ste 72245, Sheridan, WY 82801.
Public datasets and OpenAPI 3.1 specifications: [spellhausdata.com/datasets/](https://spellhausdata.com/datasets/).
