# Trading MCP Setup Guide for OpenAlgo

This guide covers how to configure the 4 MCP (Model Context Protocol) servers used with the OpenAlgo project in Cursor IDE.

## MCP Servers Overview

| Service       | Type                     | Auth Required                  | Cost              |
|---------------|--------------------------|--------------------------------|--------------------|
| Fyers         | HTTP (hosted via `npx`)  | OAuth login in browser         | Per Fyers plan     |
| Zerodha Kite  | HTTP (hosted via `npx`)  | OAuth login in Cursor          | Free               |
| TradingView   | Streamable HTTP          | API token from tradingviewapi.com | Check their plan |
| OpenAlgo      | HTTP (local via `npx`)   | None (local server)            | Free               |

## Prerequisites

- **Node.js** must be installed (required for `npx`). Verify with:
  ```bash
  node --version
  npx --version
  ```
  If not installed, download from [nodejs.org](https://nodejs.org).

## Configuration

The MCP config file is located at `.cursor/mcp.json` in this project. You can also place it globally at `~/.cursor/mcp.json`.

## Setup Instructions Per Service

### 1. Fyers

No API keys required — Fyers MCP uses browser-based OAuth, same as Kite.

1. Restart Cursor/Claude Code after adding the config
2. When Fyers MCP starts, a browser window opens for Fyers login
3. Authorize your Fyers account and the connection is established

### 2. Zerodha Kite

No API keys or installation required — Kite MCP is hosted by Zerodha and uses secure OAuth/2FA.

1. Restart Cursor after adding the config
2. In Cursor chat, type "Login to Kite"
3. A browser window opens for Zerodha 2FA authentication
4. Once authorized, Kite tools are available

Example prompts: "Show my holdings", "Get today's P&L", "Place a GTT order"

### 3. TradingView

TradingView MCP provides 11 tools: real-time quotes, historical prices, technical analysis indicators, financial news, economic calendar, and market leaderboards.

**Token expires every 30 minutes** — you need to regenerate it before each session.

To generate a token, run this in PowerShell:
```powershell
Invoke-RestMethod -Method POST -Uri "https://tradingview-data1.p.rapidapi.com/api/mcp/generate" -Headers @{"Content-Type"="application/json"; "x-rapidapi-host"="tradingview-data1.p.rapidapi.com"; "x-rapidapi-key"="YOUR_RAPIDAPI_KEY"} -Body "{}"
```

Then replace the `Bearer ...` token in both `.cursor/mcp.json` and `.mcp.json` with the new token and restart Cursor/Claude Code.

Example prompts: "Get real-time quote for NIFTY", "Show technical analysis for RELIANCE", "Get latest news for Indian markets"

### 4. OpenAlgo (Local MCP Server)

OpenAlgo's own MCP server exposes 15+ trading tools directly to AI — order placement, market data, portfolio management, all through natural language.

1. Start the OpenAlgo server locally (it runs on `http://127.0.0.1:8765`)
2. The MCP config proxies to it via `npx mcp-remote`
3. Tools become available automatically in Cursor

## Verification

After configuring, restart Cursor and check Settings → MCP & Integrations. All 4 servers should show as connected (green status).

## Troubleshooting

- **Kite OAuth not opening**: Ensure Node.js and `npx` are installed and accessible from your terminal
- **Fyers not connecting**: Verify `FIA_TOKEN` is set correctly (`echo $FIA_TOKEN` in terminal)
- **TradingView errors**: Check that your API token is valid and hasn't expired
- **OpenAlgo not connecting**: Ensure the OpenAlgo server is running locally on port 8765
