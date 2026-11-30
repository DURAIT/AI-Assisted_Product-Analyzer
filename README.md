# ReviewLens — AI Product / Food / Grocery / Medicine / Dress Analyzer

Search in **English, Tamil (தமிழ்) or Tanglish**. ReviewLens understands the query, asks follow-up
questions if it is too vague, compares listings across platforms (price, rating, reviews, popularity,
availability, delivery) and recommends what to buy, with an English summary and CSV export.

**Stack:** Python · FastAPI · LangChain · OpenAI · Pydantic · Pandas · React (Vite) + Recharts

## Features

- English / Tamil / Tanglish search with clarification and product-specific filters
- Cross-platform comparison with scoring, charts, vendor location and delivery date
- Data-grounded English summary with pros and cons, CSV export
- Clear sample-data labelling; live Google Shopping via `SERPAPI_KEY`

## Run

```powershell
# Backend (http://127.0.0.1:8000)
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env        # optional: add OPENAI_API_KEY
.venv\Scripts\python -m uvicorn app.main:app --reload

# Frontend (http://localhost:5173) — in a second terminal
cd frontend
npm install
npm run dev
```

Tests: `cd backend; .venv\Scripts\python -m pytest`

API: `POST /api/analyze`, `GET /api/filters?q=`, `GET /api/health`, `GET /api/history`, `GET /api/export/{run_id}`

## How it works

1. **Product-aware filters** — as you type, `GET /api/filters?q=` (`backend/app/filters.py`) identifies *what* you are
   searching for and returns only the questions that fit it. "refrigerator" gives brand, door type, capacity (litres),
   energy star rating and frost type; "laptop" gives processor, RAM, storage and screen size; "biryani" gives diet,
   spice level and serves. OpenAI generates these for any item; without a key a built-in table covers common
   appliances/electronics/footwear/furniture and per-category defaults cover food, grocery, medicine and dress.
   A free-text "Anything else?" box is also sent with the search. Budget and rating filters are always available.
2. `llm.understand` (LangChain `with_structured_output(QueryUnderstanding)`) translates the query, detects
   language, category (product / food / grocery / medicine / dress), budget and attributes, and may return clarifying questions.
3. `providers` fetch listings per platform (category decides which: products → Amazon/Flipkart/Google,
   food → Zomato/Swiggy, grocery → Google (live)/Zepto/Blinkit/Swiggy/Amazon/Flipkart,
   medicine → PharmEasy/1mg/Apollo/Amazon/Google, dress → Myntra/Ajio/Amazon/Flipkart/Google).
4. `analysis` (pandas) scores each listing: rating 30%, price 30%, popularity 15%, review sentiment 15%,
   availability/delivery 10%; builds the chart data and picks best overall / value / cheapest / top rated.
5. `llm.summarize` writes the English summary grounded only in the compared data. Pros and cons must relate to the
   searched product and your stated requirements (brand, capacity, type, budget), not generic filler.
6. `storage` writes `backend/data/exports/<run_id>.csv` (per run) and appends to `backend/data/summaries.csv`.

## Important: data sources

No marketplace offers a free public search API, and scraping Amazon/Flipkart/Zomato/etc. breaks their terms.
So out of the box **listings are sample (demo) data**, labelled `demo` in the UI and CSV, and the results page shows a
warning banner. Demo data is *estimated*, not live:
- **Prices** come from `backend/app/pricing.py`, which estimates a realistic market price band for the exact product
  described (brand, capacity, door type, ...) using OpenAI, or a built-in table without a key. Your budget is respected.
- **Titles and brands** use the brand you picked (or real brands for that product type). **Specs** only repeat what you
  asked for and are marked "Not verified"; no warranty or features are invented. Ratings and reviews are still sample values.
- Always confirm the real price and specs on the seller page before buying.

For real data:
- Set `SERPAPI_KEY` in `backend/.env` to get **live Google Shopping** prices (grocery, medicine, dress and products),
  each with the seller's real product image and buy link. Without a key, the Google rows fall back to demo data.
- To add real data for another platform, implement `fetch(platform, understanding) -> list[Listing]` in
  `backend/app/providers/` (partner API, Apify, SerpAPI, ...) and route it in `providers/__init__.py`.

Without `OPENAI_API_KEY` the app falls back to rule-based understanding (small Tamil/Tanglish glossary)
and template summaries; with a key, the LLM handles translation, clarification and summaries.

## Buy links and images

Every listing has a **Buy on <platform> ↗** link and an image (table + top picks). Live (SerpAPI) results use the real
product link and thumbnail. Demo rows link to the platform's own search page for the query and show a placeholder
with an icon for the product type (fridge, laptop, ...), because no real product, and no free keyless photo
service, exists behind demo data. If an image fails to load, the UI falls back to the placeholder (`fallback_image_url`).

Medicine results are price comparisons only — check the prescription requirement and consult a pharmacist/doctor.
