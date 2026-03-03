"""
Herp-Ops MCP Server
====================
This is an MCP (Model Context Protocol) server that connects AI assistants
like Claude to the Herp-Ops API. It exposes your reptile care data as "tools"
that the AI can call on your behalf.

HOW IT WORKS:
  1. You run this server locally
  2. Claude Desktop (or another MCP client) connects to it
  3. When you ask Claude "show me my reptiles", it calls the list_reptiles tool
  4. This server makes the actual API call to herpops.com and returns the data

SETUP:
  export HERP_OPS_API_KEY="your-api-key-here"
  export HERP_OPS_API_URL="https://api.herpops.com"  # optional, this is the default
  python server.py
"""

import os
from datetime import date
from typing import Optional

import httpx
from fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Configuration — pulled from environment variables
# ---------------------------------------------------------------------------

API_KEY = os.environ.get("HERP_OPS_API_KEY", "")
BASE_URL = os.environ.get("HERP_OPS_API_URL", "https://api.herpops.com").rstrip("/")

if not API_KEY:
    raise ValueError(
        "HERP_OPS_API_KEY environment variable is not set. "
        "Get your API key from your Herp-Ops account settings."
    )

# ---------------------------------------------------------------------------
# HTTP helper — all API calls go through this
# ---------------------------------------------------------------------------

def get_headers() -> dict:
    """Return auth headers for every API request."""
    return {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def api_get(path: str, params: dict = None) -> dict | list:
    """Make a GET request to the Herp-Ops API."""
    url = f"{BASE_URL}{path}"
    with httpx.Client(timeout=30) as client:
        response = client.get(url, headers=get_headers(), params=params)
        response.raise_for_status()
        return response.json()


def api_post(path: str, data: dict) -> dict:
    """Make a POST request to the Herp-Ops API."""
    url = f"{BASE_URL}{path}"
    with httpx.Client(timeout=30) as client:
        response = client.post(url, headers=get_headers(), json=data)
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Create the MCP server
# FastMCP makes this easy — just create an instance and add tools with @mcp.tool()
# ---------------------------------------------------------------------------

mcp = FastMCP(
    name="herp-ops",
    description="Manage your reptile collection via Herp-Ops. Track feedings, weight, health records, and more.",
)


# ---------------------------------------------------------------------------
# REPTILE TOOLS
# ---------------------------------------------------------------------------

@mcp.tool()
def list_reptiles() -> list:
    """
    Get all reptiles in your Herp-Ops collection.

    Returns a list of reptiles with their basic info: name, species, age, etc.
    Use this to see what reptiles you have, or to find a reptile's ID before
    calling other tools.

    Example prompts:
      - "Show me all my reptiles"
      - "What reptiles do I have?"
      - "List my snakes"
    """
    return api_get("/reptiles/")


@mcp.tool()
def get_reptile(reptile_id: int) -> dict:
    """
    Get detailed information about a specific reptile.

    Args:
        reptile_id: The numeric ID of the reptile. Use list_reptiles() to find IDs.

    Returns full details including name, species, morph, date acquired,
    enclosure info, notes, and more.

    Example prompts:
      - "Tell me about reptile #5"
      - "Show me details for my ball python"  (you'd first need to find the ID)
    """
    return api_get(f"/reptiles/{reptile_id}")


# ---------------------------------------------------------------------------
# FEEDING TOOLS
# ---------------------------------------------------------------------------

@mcp.tool()
def add_feeding_log(
    reptile_id: int,
    food_type: str,
    amount: str,
    feeding_date: Optional[str] = None,
    notes: Optional[str] = None,
) -> dict:
    """
    Log a feeding for a reptile.

    Args:
        reptile_id:    The ID of the reptile that was fed.
        food_type:     What they ate (e.g., "frozen mouse", "live cricket", "dubia roach").
        amount:        How much (e.g., "1 small mouse", "10 crickets", "2 large rats").
        feeding_date:  Date of feeding in YYYY-MM-DD format. Defaults to today.
        notes:         Any extra notes (e.g., "refused at first", "ate eagerly").

    Returns the created feeding log entry.

    Example prompts:
      - "Log that I fed my ball python a small mouse today"
      - "Record a feeding for reptile #3 — 5 crickets on March 1st"
      - "My corn snake ate 2 pinky mice, add that to the log"
    """
    if feeding_date is None:
        feeding_date = date.today().isoformat()

    payload = {
        "reptile_id": reptile_id,
        "food_type": food_type,
        "amount": amount,
        "date": feeding_date,
    }
    if notes:
        payload["notes"] = notes

    return api_post("/feeding_logs/", payload)


@mcp.tool()
def get_feeding_history(reptile_id: int, limit: int = 10) -> list:
    """
    Get recent feeding history for a reptile.

    Args:
        reptile_id: The ID of the reptile.
        limit:      How many recent feedings to return (default: 10).

    Returns a list of feeding log entries, most recent first.

    Example prompts:
      - "When did I last feed my ball python?"
      - "Show me the feeding history for reptile #3"
      - "What has my corn snake eaten in the last month?"
    """
    return api_get(f"/feeding_logs/reptile/{reptile_id}", params={"limit": limit})


# ---------------------------------------------------------------------------
# WEIGHT TOOLS
# ---------------------------------------------------------------------------

@mcp.tool()
def add_weight_entry(
    reptile_id: int,
    weight_grams: float,
    weigh_date: Optional[str] = None,
    notes: Optional[str] = None,
) -> dict:
    """
    Log a weight measurement for a reptile.

    Args:
        reptile_id:    The ID of the reptile being weighed.
        weight_grams:  Weight in grams. (Convert from oz if needed: 1 oz = 28.35g)
        weigh_date:    Date of weighing in YYYY-MM-DD format. Defaults to today.
        notes:         Any extra notes (e.g., "post-feeding weight", "pre-shed").

    Returns the created weight entry.

    Example prompts:
      - "Log that my ball python weighed 850 grams today"
      - "Record a weight of 120g for reptile #7"
      - "My bearded dragon is 340 grams, add that to the weight log"
    """
    if weigh_date is None:
        weigh_date = date.today().isoformat()

    payload = {
        "reptile_id": reptile_id,
        "weight_grams": weight_grams,
        "date": weigh_date,
    }
    if notes:
        payload["notes"] = notes

    return api_post("/weight/", payload)


@mcp.tool()
def get_weight_history(reptile_id: int, limit: int = 10) -> list:
    """
    Get weight history for a reptile to track growth over time.

    Args:
        reptile_id: The ID of the reptile.
        limit:      How many recent entries to return (default: 10).

    Returns a list of weight entries, most recent first.

    Example prompts:
      - "Show me the weight history for my ball python"
      - "How much has reptile #3 grown?"
      - "Is my bearded dragon gaining weight properly?"
    """
    return api_get(f"/weight/reptile/{reptile_id}", params={"limit": limit})


# ---------------------------------------------------------------------------
# HEALTH RECORD TOOLS
# ---------------------------------------------------------------------------

@mcp.tool()
def add_health_record(
    reptile_id: int,
    title: str,
    description: str,
    record_date: Optional[str] = None,
    record_type: Optional[str] = None,
) -> dict:
    """
    Log a health record or note for a reptile.

    Use this for vet visits, illness observations, treatments, shed events,
    behavioral changes, or any health-related note.

    Args:
        reptile_id:   The ID of the reptile.
        title:        Short title for the record (e.g., "Vet Visit", "Respiratory Infection").
        description:  Detailed notes about what happened, what was observed, treatment, etc.
        record_date:  Date in YYYY-MM-DD format. Defaults to today.
        record_type:  Category of record. Examples: "vet_visit", "illness", "treatment",
                      "observation", "shed", "general". Optional.

    Returns the created health record.

    Example prompts:
      - "Log that my ball python had a vet visit today — clean bill of health"
      - "Add a health note for reptile #2: noticed wheezing, possible RI"
      - "Record that my corn snake completed a full shed today"
    """
    if record_date is None:
        record_date = date.today().isoformat()

    payload = {
        "reptile_id": reptile_id,
        "title": title,
        "description": description,
        "date": record_date,
    }
    if record_type:
        payload["record_type"] = record_type

    return api_post("/health_records/", payload)


@mcp.tool()
def get_health_records(reptile_id: int, limit: int = 10) -> list:
    """
    Get health records for a reptile.

    Args:
        reptile_id: The ID of the reptile.
        limit:      How many recent records to return (default: 10).

    Returns a list of health records, most recent first.

    Example prompts:
      - "Show me the health history for my ball python"
      - "Has reptile #3 had any health issues recently?"
      - "When was the last vet visit for my bearded dragon?"
    """
    return api_get(f"/health_records/reptile/{reptile_id}", params={"limit": limit})


# ---------------------------------------------------------------------------
# Entry point — run the MCP server
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # mcp.run() starts the server using stdio transport by default,
    # which is what Claude Desktop and most MCP clients expect.
    print(f"Starting Herp-Ops MCP Server...")
    print(f"  API Base URL: {BASE_URL}")
    print(f"  API Key: {'*' * (len(API_KEY) - 4)}{API_KEY[-4:] if len(API_KEY) >= 4 else '****'}")
    print(f"  Tools available: list_reptiles, get_reptile, add_feeding_log,")
    print(f"                   get_feeding_history, add_weight_entry, get_weight_history,")
    print(f"                   add_health_record, get_health_records")
    mcp.run()
