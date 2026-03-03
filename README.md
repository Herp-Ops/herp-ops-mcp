# Herp-Ops MCP Server 🦎

Connect Claude (or any AI assistant) directly to your [Herp-Ops](https://herpops.com) reptile collection.

## What is MCP?

MCP (Model Context Protocol) is a standard that lets AI assistants like Claude talk to external services and tools. Instead of copying/pasting data into a chat, you connect the AI directly to the service — so you can just ask "log that I fed my ball python today" and it actually does it.

Think of it like giving Claude a set of hands to work with your Herp-Ops data.

## What This Server Does

This MCP server exposes 8 tools that Claude can use to interact with your Herp-Ops account:

| Tool | What it does |
|------|-------------|
| `list_reptiles` | Get all your reptiles |
| `get_reptile` | Get details for a specific reptile |
| `add_feeding_log` | Log a feeding |
| `get_feeding_history` | See recent feedings for a reptile |
| `add_weight_entry` | Record a weight measurement |
| `get_weight_history` | See weight history / growth chart |
| `add_health_record` | Log a health note or vet visit |
| `get_health_records` | See health history for a reptile |

---

## Setup

### 1. Install dependencies

```bash
# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate   # Mac/Linux
# or: venv\Scripts\activate  (Windows)

# Install the required packages
pip install fastmcp httpx
```

### 2. Get your API key

Log into [herpops.com](https://herpops.com), go to **Settings → API**, and copy your API key.

### 3. Set environment variables

```bash
export HERP_OPS_API_KEY="your-api-key-here"

# Optional — only needed if you're using a non-production environment
export HERP_OPS_API_URL="https://api.herpops.com"
```

### 4. Run the server

```bash
python server.py
```

You should see:
```
Starting Herp-Ops MCP Server...
  API Base URL: https://api.herpops.com
  API Key: ****xxxx
  Tools available: list_reptiles, get_reptile, ...
```

> The server runs in "stdio" mode — it waits for an MCP client (like Claude Desktop) to connect. You won't see a web UI. That's normal.

---

## Connecting to Claude Desktop

Claude Desktop supports MCP servers natively. Here's how to connect:

### 1. Find your Claude Desktop config file

- **Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

### 2. Add this server to the config

Open the config file and add the `herp-ops` entry under `mcpServers`:

```json
{
  "mcpServers": {
    "herp-ops": {
      "command": "python",
      "args": ["/full/path/to/herp-ops-mcp/server.py"],
      "env": {
        "HERP_OPS_API_KEY": "your-api-key-here",
        "HERP_OPS_API_URL": "https://api.herpops.com"
      }
    }
  }
}
```

> **Important:** Use the full absolute path to `server.py`, not a relative path.

### 3. Restart Claude Desktop

Quit and reopen Claude Desktop. You should see a 🔌 icon in the chat input area — click it to verify the Herp-Ops tools are connected.

---

## Example Prompts to Try

Once connected, you can talk to Claude naturally:

**Viewing your collection:**
- *"Show me all my reptiles"*
- *"What reptiles do I have in my collection?"*
- *"Give me details on reptile #5"*

**Logging feedings:**
- *"Log that I fed my ball python a small frozen mouse today"*
- *"Record a feeding for reptile #3 — 10 large crickets on March 1st"*
- *"My corn snake refused food again today, add that to the feeding log with a note"*

**Tracking weight:**
- *"My ball python weighed 850g today, log that"*
- *"Show me the weight history for reptile #2 — is he growing?"*
- *"Log a weight of 340 grams for my bearded dragon"*

**Health records:**
- *"Log a vet visit for reptile #1 today — clean bill of health, no issues"*
- *"Add a health note: my ball python completed a full shed"*
- *"Show me the health history for my oldest snake"*

**Combined queries:**
- *"List all my reptiles, then show me the last 5 feedings for each one"*
- *"Which of my reptiles hasn't been fed in the longest time?"*
- *"Give me a full summary of reptile #3's recent activity"*

---

## Project Structure

```
herp-ops-mcp/
├── server.py        # The MCP server — all the tools live here
├── pyproject.toml   # Python package config and dependencies
└── README.md        # This file
```

## How It Works (For the Curious)

```
You → Claude Desktop → MCP Protocol → server.py → Herp-Ops API → Your Data
```

1. You type a message in Claude Desktop
2. Claude decides which tool(s) to call
3. Claude Desktop sends the tool call to `server.py` via stdin/stdout (stdio transport)
4. `server.py` makes an HTTP request to the Herp-Ops API using your API key
5. The result comes back to Claude, which formats a response for you

The `fastmcp` library handles all the protocol details. Your job (and this server's job) is just to define the tools and make the API calls.

---

## Troubleshooting

**"HERP_OPS_API_KEY environment variable is not set"**
→ Make sure you set the env var before running. Double-check it's exported (not just assigned).

**Tools not showing up in Claude Desktop**
→ Check that the path in `claude_desktop_config.json` is the full absolute path to `server.py`.
→ Make sure Python is in your PATH, or use the full path to the Python binary.

**API errors (401 Unauthorized)**
→ Your API key is invalid or expired. Get a fresh one from Herp-Ops account settings.

**API errors (404 Not Found)**
→ The reptile ID doesn't exist. Use `list_reptiles` to find valid IDs.

---

## Contributing

This is a reference implementation for the Herp-Ops API. If the API adds new endpoints (sheds, breeding, enclosures, etc.), adding a new tool is as simple as:

```python
@mcp.tool()
def get_shed_history(reptile_id: int) -> list:
    """Get shed history for a reptile."""
    return api_get(f"/sheds/reptile/{reptile_id}")
```

That's literally it. FastMCP handles the rest.
