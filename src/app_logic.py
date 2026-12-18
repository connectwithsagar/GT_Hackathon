"""Small, explainable ranking engine over an explicitly fictional retail catalog."""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CITIES = ("Delhi", "Mumbai", "Pune", "Bengaluru")
CATEGORIES = ("Drinks", "Meals", "Snacks")
SCENARIOS = ("unspecified", "hot", "mild", "cold")
PREFERENCES = ("any", "cold", "hot")
REQUEST_KEYS = {"query", "city", "category", "scenario", "preference", "budget", "favorites"}
TOKEN = re.compile(r"[a-z0-9]+")
INTENTS = {"drink": "Drinks", "drinks": "Drinks", "thirsty": "Drinks", "beverage": "Drinks",
           "coffee": "Drinks", "tea": "Drinks", "meal": "Meals", "lunch": "Meals",
           "dinner": "Meals", "hungry": "Meals", "snack": "Snacks", "snacks": "Snacks"}


def load_catalog(path=ROOT / "data/catalog.json"):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Catalog must be a nonempty list.")
    seen = set()
    for item in rows:
        if not isinstance(item, dict) or set(item) != {"id", "name", "category", "price", "temperature", "tags", "cities"}:
            raise ValueError("Invalid catalog structure.")
        if (not isinstance(item["id"], str) or not re.fullmatch(r"P[0-9]{2}", item["id"])
                or item["id"] in seen or not isinstance(item["name"], str) or not item["name"].strip()
                or item["category"] not in CATEGORIES or type(item["price"]) is not int or item["price"] <= 0
                or item["temperature"] not in ("cold", "hot", "warm", "ambient")
                or not isinstance(item["tags"], list) or not all(isinstance(t,str) and t.strip() for t in item["tags"])
                or not isinstance(item["cities"], list) or not item["cities"] or not all(c in CITIES for c in item["cities"])):
            raise ValueError("Invalid catalog item.")
        seen.add(item["id"])
    return rows


def validate_context(payload, catalog):
    if not isinstance(payload, dict) or set(payload) - REQUEST_KEYS:
        raise ValueError("Unexpected request fields.")
    query = payload.get("query", "")
    if not isinstance(query, str) or len(query) > 300:
        raise ValueError("Enter a request of at most 300 characters.")
    fields = {"city": (CITIES, "Delhi"), "category": (("any", *CATEGORIES), "any"),
              "scenario": (SCENARIOS, "unspecified"), "preference": (PREFERENCES, "any")}
    context = {"query": query.strip()}
    for field, (allowed, default) in fields.items():
        value = payload.get(field, default)
        if value not in allowed:
            raise ValueError(f"Invalid {field} selection.")
        context[field] = value
    budget = payload.get("budget", None)
    if budget is not None and (type(budget) is not int or not 1 <= budget <= 100000):
        raise ValueError("Budget must be a positive whole number or blank.")
    context["budget"] = budget
    favorites = payload.get("favorites", [])
    known = {i["id"] for i in catalog}
    if not isinstance(favorites, list) or len(favorites) > len(known) or not all(isinstance(v, str) and v in known for v in favorites):
        raise ValueError("Invalid session favorites.")
    context["favorites"] = set(favorites)
    return context


def recommend(payload, catalog):
    ctx = validate_context(payload, catalog)
    # Negations and other natural-language nuances are not reliably interpreted.
    # Explicit category and budget are hard filters; request words are ranking hints only.
    words = set(TOKEN.findall(ctx["query"].lower()))
    intents = {category for word, category in INTENTS.items() if word in words}
    negated = bool(words & {"no", "not", "avoid", "without", "never"})
    if negated:
        intents = set()
        words = set()
    results = []
    excluded = {"city": 0, "category": 0, "budget": 0}
    for item in catalog:
        if ctx["city"] not in item["cities"]:
            excluded["city"] += 1
            continue
        if ctx["category"] != "any" and item["category"] != ctx["category"]:
            excluded["category"] += 1
            continue
        if ctx["budget"] is not None and item["price"] > ctx["budget"]:
            excluded["budget"] += 1
            continue
        factors = []
        if item["category"] in intents:
            factors.append({"label": "Request category", "points": 4})
        overlap = words & set(TOKEN.findall(" ".join([item["name"], *item["tags"]]).lower()))
        if overlap:
            factors.append({"label": "Matching terms: " + ", ".join(sorted(overlap)), "points": min(6, 2 * len(overlap))})
        if ctx["preference"] != "any" and item["temperature"] == ctx["preference"]:
            factors.append({"label": "Serving preference", "points": 5})
        if ((ctx["scenario"] == "hot" and item["temperature"] == "cold")
                or (ctx["scenario"] == "cold" and item["temperature"] == "hot")):
            factors.append({"label": "Weather scenario match", "points": 3})
        if item["id"] in ctx["favorites"]:
            factors.append({"label": "Session favorite", "points": 2})
        results.append({**item, "score": sum(f["points"] for f in factors), "factors": factors})
    results.sort(key=lambda i: (-i["score"], i["price"], i["id"]))
    return {"items": results, "eligible": len(results), "excluded": excluded,
            "query_notice": "Free-text negation is not supported; request words were ignored. Use the explicit filters." if negated else
            "Free-text cues influence ranking; only city, category and budget are strict filters."}
