"""Platform search/product links and placeholder images for listings without live data."""
from urllib.parse import quote, quote_plus

SEARCH_URLS = {
    "amazon": "https://www.amazon.in/s?k={q}",
    "flipkart": "https://www.flipkart.com/search?q={q}",
    "google": "https://www.google.com/search?tbm=shop&q={q}&gl=in",
    "zomato": "https://www.zomato.com/search?q={q}",
    "swiggy": "https://www.swiggy.com/search?query={q}",
    "zepto": "https://www.zeptonow.com/search?query={q}",
    "blinkit": "https://blinkit.com/s/?q={q}",
    "pharmeasy": "https://pharmeasy.in/search/all?name={q}",
    "1mg": "https://www.1mg.com/search/all?name={q}",
    "apollo": "https://www.apollopharmacy.in/search-medicines/{q}",
    "myntra": "https://www.myntra.com/{q}",
    "ajio": "https://www.ajio.com/search/?text={q}",
}
EMOJI = {"product": "📦", "food": "🍛", "grocery": "🛒", "medicine": "💊", "dress": "👗"}
COLORS = {"product": "#4f46e5", "food": "#ea580c", "grocery": "#16a34a", "medicine": "#0891b2", "dress": "#db2777"}


def search_url(platform: str, query: str) -> str:
    """Link to the platform's own search page for this query."""
    tpl = SEARCH_URLS.get(platform, SEARCH_URLS["google"])
    q = quote(query.strip().replace(" ", "-")) if platform in ("apollo", "myntra") else quote_plus(query.strip())
    return tpl.format(q=q)


def placeholder_image(category: str, label: str, emoji: str = "") -> str:
    """Offline placeholder (SVG data URI). Live results carry the real product image instead."""
    color, emoji = COLORS.get(category, "#4f46e5"), emoji or EMOJI.get(category, "📦")
    text = (label[:22] + "…") if len(label) > 22 else label
    text = "".join(c for c in text.replace("&", "and") if c not in "<>#'\"")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'>"
           f"<rect width='160' height='160' rx='14' fill='{color}' fill-opacity='0.14'/>"
           f"<text x='80' y='88' font-size='56' text-anchor='middle'>{emoji}</text>"
           f"<text x='80' y='130' font-size='11' text-anchor='middle' fill='{color}' font-family='sans-serif'>{text}</text></svg>")
    return "data:image/svg+xml;utf8," + quote(svg, safe="/:=,;")

