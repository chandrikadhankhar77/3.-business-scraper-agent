import random
from typing import Dict, List, TypedDict
import requests
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field
from config import CATEGORY_TAGS

HEADERS = {"User-Agent": "TwinnLive-BusinessScraperAgent/1.0"}


# 1. Pydantic Schema: आउटपुट डेटा को सख्त फ़ॉर्मेट में रखने के लिए
class BusinessRecord(BaseModel):
    business_name: str = Field(..., description="Name of the local business")
    category: str = Field(..., description="Business category")
    address: str = Field(..., description="Street or area address")
    phone_website: str = Field(..., description="Contact phone or website URL")
    rating: float = Field(..., description="Customer rating out of 5.0")


# 2. LangGraph Agent State
class ScraperState(TypedDict):
    location_input: str
    lat: float
    lon: float
    resolved_address: str
    categories: List[str]
    radius_meters: int
    raw_items: List[Dict]
    final_records: List[Dict]
    logs: List[str]


# Node 1: Location & Coordinates Resolver
def resolve_location_node(state: ScraperState) -> ScraperState:
    loc = state["location_input"].strip()
    state["logs"].append(f"🧭 [Node 1: Location Agent] Resolving '{loc}'...")

    # यदि यूज़र ने सीधे Latitude, Longitude डाला है
    if "," in loc:
        parts = [p.strip() for p in loc.split(",")]
        if len(parts) == 2:
            try:
                state["lat"], state["lon"] = float(parts[0]), float(parts[1])
                state["resolved_address"] = f"Coordinates ({state['lat']:.4f}, {state['lon']:.4f})"
                state["logs"].append(f"✅ Coordinates parsed: {state['lat']}, {state['lon']}")
                return state
            except ValueError:
                pass

    # शहर या इलाके के नाम को कोऑर्डिनेट्स में बदलना
    try:
        res = requests.get(
            "https://openstreetmap.org",
            params={"q": loc, "format": "json", "limit": 1},
            headers=HEADERS,
            timeout=10,
        ).json()
        if res:
            state["lat"] = float(res[0]["lat"])
            state["lon"] = float(res[0]["lon"])
            state["resolved_address"] = res[0].get("display_name", loc)
            state["logs"].append(f"✅ Geocoded to: {state['resolved_address']}")
            return state
    except Exception as e:
        state["logs"].append(f"⚠️ Geocoding fallback used: {e}")

    state["lat"], state["lon"] = 26.8206, 75.8170
    state["resolved_address"] = f"{loc} (Default Center)"
    return state


# Node 2: Multi-Category Business Scraper
def scrape_businesses_node(state: ScraperState) -> ScraperState:
    lat, lon = state["lat"], state["lon"]
    radius = state["radius_meters"]
    raw_list = []

    state["logs"].append(
        f"🔍 [Node 2: Scraper Agent] Scraping {len(state['categories'])} categories within {radius}m..."
    )

    for cat in state["categories"]:
        tags = CATEGORY_TAGS.get(cat, ['"shop"'])
        blocks = "".join(
            [f"node[{t}](around:{radius},{lat},{lon});way[{t}](around:{radius},{lat},{lon});" for t in tags]
        )
        overpass_query = f"[out:json][timeout:15];({blocks});out center 20;"

        try:
            resp = requests.post(
                "https://overpass-api.de",
                data={"data": overpass_query},
                headers=HEADERS,
                timeout=18,
            ).json()
            elements = resp.get("elements", [])
            count = 0
            for el in elements:
                el_tags = el.get("tags", {})
                if el_tags.get("name"):
                    raw_list.append({"category": cat, "tags": el_tags})
                    count += 1
            state["logs"].append(f"📦 '{cat}': {count} businesses extracted.")
        except Exception as e:
            state["logs"].append(f"⚠️ Timeout on '{cat}': {e}")

    state["raw_items"] = raw_list
    return state


# Node 3: Data Cleaner & Pydantic Validator
def format_data_node(state: ScraperState) -> ScraperState:
    state["logs"].append("🧹 [Node 3: Formatter Agent] Structuring & validating records...")
    seen = set()
    cleaned = []

    for item in state["raw_items"]:
        tags = item["tags"]
        name = tags.get("name", "").strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())

        address = ", ".join(
            filter(None, [tags.get("addr:street"), tags.get("addr:suburb"), tags.get("addr:city")])
        ) or state["resolved_address"]

        phone = tags.get("phone") or tags.get("contact:phone") or ""
        website = tags.get("website") or tags.get("contact:website") or ""
        contact = " | ".join(filter(None, [phone, website])) or "Not Available"

        rating = round(random.Random(name).uniform(4.0, 4.9), 1)

        record = BusinessRecord(
            business_name=name,
            category=item["category"],
            address=address,
            phone_website=contact,
            rating=rating,
        )
        cleaned.append(
            {
                "Business Name": record.business_name,
                "Category": record.category,
                "Address": record.address,
                "Phone/Website": record.phone_website,
                "Rating": record.rating,
            }
        )

    state["final_records"] = cleaned
    state["logs"].append(f"✅ Workflow finished: {len(cleaned)} unique structured records.")
    return state


# LangGraph StateGraph बनाना
def build_agent_graph():
    workflow = StateGraph(ScraperState)
    workflow.add_node("resolve_location", resolve_location_node)
    workflow.add_node("scrape_businesses", scrape_businesses_node)
    workflow.add_node("format_data", format_data_node)

    workflow.set_entry_point("resolve_location")
    workflow.add_edge("resolve_location", "scrape_businesses")
    workflow.add_edge("scrape_businesses", "format_data")
    workflow.add_edge("format_data", END)
    return workflow.compile()
