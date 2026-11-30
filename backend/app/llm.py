"""LangChain + OpenAI layer: multilingual query understanding and English summaries.

Both functions fall back to deterministic heuristics when no OPENAI_API_KEY is set
(or the call fails), so the app stays usable offline.
"""
import logging
import re

from .config import settings
from .schemas import QueryUnderstanding, Recommendation, ScoredListing, SummaryText

log = logging.getLogger(__name__)
TAMIL_RE = re.compile(r"[஀-௿]")

# Small offline glossary for the heuristic fallback (the LLM handles the long tail).
GLOSSARY = {
    "மடிக்கணினி": "laptop", "கைபேசி": "mobile phone", "அலைபேசி": "mobile phone", "தொலைக்காட்சி": "television",
    "பிரியாணி": "biryani", "தோசை": "dosa", "இட்லி": "idli", "அரிசி": "rice", "பால்": "milk",
    "காபி": "coffee", "செருப்பு": "slippers", "குளிர்சாதன": "refrigerator", "விலை": "price",
    "vilai": "price", "venum": "", "venuma": "", "enakku": "", "nalla": "good", "sapadu": "meals",
    "mobile": "mobile phone", "laptop": "laptop", "arisi": "rice", "paal": "milk", "kadai": "shop",
    "sappadu": "meals", "chappal": "slippers", "fridge": "refrigerator", "tv": "television",
    "kudu": "", "மருந்து": "medicine", "marundhu": "medicine", "maathirai": "tablet",
    "புடவை": "saree", "உடை": "dress", "udai": "dress", "thuni": "clothes", "sollu": "", "best": "best", "cheap": "cheap", "pesu": "", "ரூபாய்": "", "ரூ": "",
}
TANGLISH_MARKERS = {"venum", "venuma", "enakku", "nalla", "vilai", "sapadu", "sappadu", "kudu", "sollu",
                    "irukku", "evlo", "yenna", "enna", "ku", "oru", "romba", "arisi", "paal", "kadai"}
FOOD_WORDS = {"biryani", "dosa", "idli", "pizza", "burger", "meals", "parotta", "chicken", "noodles", "pongal",
              "sappadu", "sapadu", "tiffin", "restaurant", "thali", "பிரியாணி", "தோசை", "இட்லி"}
GROCERY_WORDS = {"rice", "milk", "oil", "dal", "atta", "sugar", "vegetables", "eggs", "bread", "tea", "coffee",
                 "arisi", "paal", "grocery", "அரிசி", "பால்", "காபி"}
MEDICINE_WORDS = {"medicine", "tablet", "tablets", "syrup", "capsule", "paracetamol", "ointment", "pharmacy",
                  "marundhu", "maathirai", "crocin", "dolo", "vitamin", "மருந்து"}
DRESS_WORDS = {"dress", "saree", "kurta", "kurti", "shirt", "jeans", "lehenga", "clothes", "tshirt", "t-shirt",
               "frock", "gown", "udai", "thuni", "உடை", "புடவை"}
STOP = {"i", "want", "need", "to", "buy", "a", "an", "the", "for", "me", "please", "best", "good", "in", "of"}

CLARIFY = {
    "product": ["What is your maximum budget (₹)?", "Any must-have features or preferred brand?",
                "What will you mainly use it for?"],
    "food": ["Veg or non-veg?", "What is your budget per person (₹)?", "Any spice level or dietary preference?"],
    "medicine": ["Which medicine / strength (e.g. 500 mg) and pack size?", "Do you have a prescription?",
                 "What is your budget (₹)?"],
    "dress": ["Which size and for whom (women / men / kids)?", "Preferred colour, fabric or occasion?",
              "What is your budget (₹)?"],
    "grocery": ["What quantity or pack size do you need?", "Any preferred brand or organic only?",
                "What is your budget (₹)?"],
}


def llm_available() -> bool:
    return bool(settings.openai_api_key)


def _chat():
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0)


# ----------------------------------------------------------------- understanding
def _heuristic_understand(query: str, extra: str) -> QueryUnderstanding:
    text = f"{query} {extra}".strip()
    tokens = re.findall(r"[\w஀-௿']+", text.lower())
    if TAMIL_RE.search(text):
        lang = "tamil"
    elif TANGLISH_MARKERS & set(tokens):
        lang = "tanglish"
    else:
        lang = "english"
    eng = [GLOSSARY.get(t, t) for t in tokens]
    eng = [t for t in eng if t and t not in STOP]
    english = " ".join(dict.fromkeys(" ".join(eng).split())) or query
    words = set(english.split())
    category = ("medicine" if words & MEDICINE_WORDS else "dress" if words & DRESS_WORDS else
                "food" if words & FOOD_WORDS else "grocery" if words & GROCERY_WORDS else "product")
    budget = None
    m = re.search(r"(?:under|below|₹|rs\.?|ரூ|budget)\s*(\d[\d,]*)|(\d[\d,]*)\s*(?:rupees|rs|ரூபாய்)", text.lower())
    if m:
        budget = float((m.group(1) or m.group(2)).replace(",", ""))
    core = [w for w in english.split() if not w.isdigit() and w not in {"under", "below", "rs", "rupees", "budget"}]
    vague = len(core) <= 2 and budget is None and not extra.strip()
    return QueryUnderstanding(
        original_query=query, english_query=" ".join(core) or english, language=lang, category=category,
        needs_clarification=vague, questions=CLARIFY[category] if vague else [], budget_max=budget,
        attributes=re.findall(r"\d+\s?(?:gb|tb|inch|mp|kg|l)\b", text.lower()),
    )


def understand(query: str, extra: str = "") -> tuple[QueryUnderstanding, str]:
    """Returns (understanding, mode) where mode is 'openai' or 'heuristic'."""
    if llm_available():
        try:
            from langchain_core.prompts import ChatPromptTemplate

            prompt = ChatPromptTemplate.from_messages([
                ("system",
                 "You are the query-understanding step of a shopping/food/grocery/medicine/dress comparison assistant for India. "
                 "The user may write English, Tamil script, or Tanglish (Tamil in Latin letters). "
                 "Translate to a concise English search phrase, detect language, classify category "
                 "(product | food | grocery | medicine | dress), extract budget in INR and key attributes. "
                 "Set needs_clarification=true ONLY when the request is too vague to compare meaningfully "
                 "(e.g. just 'laptop') AND no extra details were given; then ask at most 3 short questions in the "
                 "SAME language/script the user used. If extra details are provided, never ask again."),
                ("human", "Query: {query}\nExtra details from user: {extra}"),
            ])
            chain = prompt | _chat().with_structured_output(QueryUnderstanding)
            result = chain.invoke({"query": query, "extra": extra or "(none)"})
            result.original_query = query
            if extra.strip():
                result.needs_clarification, result.questions = False, []
            return result, "openai"
        except Exception as exc:
            log.warning("OpenAI understanding failed, using heuristics: %s", exc)
    return _heuristic_understand(query, extra), "heuristic"


# ----------------------------------------------------------------- summary
def _heuristic_summary(q: QueryUnderstanding, rec: Recommendation, scored: list[ScoredListing]) -> SummaryText:
    b, c, v = rec.best_overall, rec.cheapest, rec.best_value
    pros = [f"{b.platform.title()} offers the best balance: ₹{b.price:,.0f}, rated {b.rating}/5 "
            f"({b.review_count:,} reviews)."]
    if c and c is not b:
        pros.append(f"Lowest price is on {c.platform.title()} at ₹{c.price:,.0f}.")
    cons = []
    oos = [s for s in scored if not s.in_stock]
    if oos:
        cons.append(f"{len(oos)} listing(s) are currently out of stock.")
    if b.rating < 4:
        cons.append("Ratings for the top pick are only moderate; read recent reviews first.")
    if any(s.source == "demo" for s in scored):
        cons.append("Some data is demo/sample data, not live marketplace prices.")
    return SummaryText(
        headline=f"Best pick for “{q.english_query}”: {b.title} on {b.platform.title()}",
        summary=(f"We compared {len(scored)} listings across {len({s.platform for s in scored})} platforms on price, "
                 f"rating, popularity, review sentiment and availability. “{b.title}” scores highest "
                 f"({b.score}/100). Best value: {v.title} ({v.platform.title()})."),
        pros=pros, cons=cons or ["No major concerns found in the compared listings."],
        buy_advice=f"Buy {b.title} from {b.platform.title()}."
                   + f" Sold by {b.vendor_name} ({b.vendor_location}), expected delivery {b.delivery_date}."
                   + (f" Or choose {c.title} on {c.platform.title()} if saving money matters most." if c and c is not b else ""),
    )


def summarize(q: QueryUnderstanding, rec: Recommendation, scored: list[ScoredListing]) -> tuple[SummaryText, str]:
    if not scored or not rec.best_overall:
        return SummaryText(headline="No results", summary="No listings were found.", buy_advice="Try another query."), "heuristic"
    if llm_available():
        try:
            from langchain_core.prompts import ChatPromptTemplate

            table = "\n".join(
                f"{s.rank}. [{s.platform}] {s.title} | ₹{s.price:,.0f} | {s.rating}★ ({s.review_count} reviews) | "
                f"sentiment {s.sentiment} | {'in stock' if s.in_stock else 'OUT OF STOCK'} | vendor {s.vendor_name} "
                f"({s.vendor_location}) | delivery by {s.delivery_date} | "
                f"score {s.score} | {s.specs}" for s in scored[:12])
            prompt = ChatPromptTemplate.from_messages([
                ("system",
                 "You write the final buying summary in clear, friendly ENGLISH (even if the user wrote Tamil/Tanglish). "
                 "Use ONLY the data given; never invent prices, ratings, warranty or features that are not in the data. "
                 "Every pro and con must be about THIS product type and the user's stated requirements (brand, capacity, "
                 "type, budget): say whether the listing matches them, how its price compares with the other listings, and "
                 "delivery/stock/rating facts. Never give generic filler like 'standard build quality'. If specs are marked "
                 "'Not verified', say the match must be confirmed on the seller page. Mention the vendor, its location and the delivery date of the top pick, plus trade-offs, and flag "
                 "demo data if source=demo. Keep summary under 90 words, 2-4 pros, 1-3 cons."),
                ("human",
                 "User searched: {orig}\nUser wanted: {q} (category {cat}, budget {budget}, needs {attrs})\n"
                 "Best overall: {best}\nBest value: {value}\nCheapest: {cheap}\n\nRanked listings:\n{table}\n"
                 "Data source of top pick: {src}"),
            ])
            chain = prompt | _chat().with_structured_output(SummaryText)
            out = chain.invoke({
                "orig": q.original_query, "q": q.english_query, "cat": q.category, "budget": q.budget_max or "unspecified",
                "attrs": ", ".join(q.attributes) or "none",
                "best": f"{rec.best_overall.title} ({rec.best_overall.platform})",
                "value": f"{rec.best_value.title} ({rec.best_value.platform})",
                "cheap": f"{rec.cheapest.title} ({rec.cheapest.platform})", "table": table,
                "src": rec.best_overall.source})
            return out, "openai"
        except Exception as exc:
            log.warning("OpenAI summary failed, using heuristics: %s", exc)
    return _heuristic_summary(q, rec, scored), "heuristic"
