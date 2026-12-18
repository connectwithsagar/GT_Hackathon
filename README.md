# ContextRetail — Explainable Recommendation Lab

An interactive retail recommendation demo that ranks a fictional catalog against a shopping request, explicit city and category filters, a budget, serving preferences, and manually selected weather scenarios.

The original hackathon concept explored personalized retail assistance. This portfolio upgrade keeps the core context-aware idea, but removes name-based identification, automatic IP lookup, cloud memory, and mandatory external APIs. The result is reproducible locally with Python alone.

## Features

- **Context-aware ranking:** lightweight English keyword matching and category intent signals.
- **Strict constraints:** city availability, product category, and a maximum price filter.
- **Explainability:** each product displays its match score and the contribution of each positive ranking factor.
- **Session favorites:** favorite a product to boost it during this tab session. Reset clears favorites and context.
- **Transparent demo:** fictional products, price values and sample availability; no real store inventory or live weather claims.
- **Responsive workspace:** context form, ranked product cards, empty-result handling and accessible controls.

## Architecture

```mermaid
flowchart LR
  U[Browser context form] --> A[POST /api/recommend]
  C[Fictional JSON catalog] --> R[Ranker]
  A --> V[Bounded validated context]
  V --> R
  R --> F[City, category, budget filters]
  F --> S[Score and explain]
  S --> U
```

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, vanilla JavaScript |
| API | Python WSGI |
| Ranking | Deterministic rules, lexical matching, stable sorting |
| Catalog | Validated JSON fixture |
| Verification | Python unittest, JavaScript syntax checks, CI |

## Run locally

Python 3.12 is tested. No API keys, packages, cloud account or MongoDB database are required.

```bash
git clone https://github.com/connectwithsagar/GT_Hackathon.git
cd GT_Hackathon
python -m src.app
```

Open http://127.0.0.1:7860. The local server binds to loopback by default. To test another local port, set `PORT` before running.

Example: select **Delhi**, choose **Hot day**, enter **coffee**, and set the budget to **₹180**. The tested endpoint ranks Cold brew coffee first at 9 points: 4 for drink-category intent, 2 for the matching term and 3 for the hot-weather serving match. These are demo prices, not live offers.

## Ranking methodology

Each candidate first passes the city, category and budget constraints. Matching candidates are sorted by descending score, then ascending price and product ID for stable ties.

| Signal | Points |
| --- | ---: |
| Detected request category | +4 |
| Matching query terms | +2 per term, maximum +6 |
| Explicit serving preference match | +5 |
| Selected hot/cold weather scenario match | +3 |
| Session favorite | +2 |

The serving preference and free-text signals are ranking boosts, not exclusion filters. If the request includes a basic negation token, query-derived signals are ignored and the interface explains why. The engine is not an LLM, semantic search, allergen checker, or dietary assistant. It does not infer emotions, identity, true location or dietary restrictions. Use the explicit filters for hard constraints.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | / | Browser workspace |
| GET | /health | Local health check |
| GET | /api/catalog | Fictional catalog and allowed city/category values |
| POST | /api/recommend | Validate context and return ranked products with explanations |

Example JSON request:

```json
{
  "query": "coffee",
  "city": "Delhi",
  "category": "Drinks",
  "scenario": "hot",
  "preference": "any",
  "budget": 180,
  "favorites": []
}
```

No user profiles are stored. Favorites are held in browser memory and sent only as product IDs in each recommendation request. Reloading the page clears them. The demo does not expose arbitrary files or log request bodies.

## Tests

```bash
python -m unittest discover -s tests -v
node --check src/ui/static/app.js
```

Thirteen tests cover strict filters, weather/intent ranking, score explanations, session isolation, negation and invalid input, catalog validation, API responses, static allowlisting and security headers. A local HTTP smoke test also verified the recommendation endpoint. Full browser rendering and hosted deployment are not yet verified.

## Legacy data and deployment

The previous [Hugging Face prototype](https://huggingface.co/spaces/Sagar8528/Context_Retail_AI) is not automatically updated by this repository change. Restrict the old version if it is still publicly available: it used name-based profile lookup and stored preferences without authentication. Its legacy customer CSV, database code, and hardcoded weather credential are excluded from this proposed version. They remain in previous Git commits; confirm the dataset's provenance and whether it is safe to publish. Rotate/revoke the old weather credential. If other historical credentials were committed, rotate those too.

No cloud database records have been modified. The new app has no user accounts, no persistent memory, no location or weather API, and no live retail integration. The bundled WSGI server is for local development, not an internet-facing production setup. A future deployment should use a production WSGI server, TLS, rate limits and controlled catalog management.

## Roadmap

- Merchant-managed product catalogs with inventory validation.
- Optional weather integration only with explicit city consent and verified sources.
- Authenticated, opt-in preference profiles and removal controls.
- Ranking quality benchmarks, and optional grounded language generation with validated catalog facts.

Developed by Sagar Singh.
