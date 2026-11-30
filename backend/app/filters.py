"""Work out WHAT the user is searching for, then return the filter questions that make sense for it.

Order of preference: OpenAI (any product, any language) -> built-in product-type table -> category defaults.
"""
import logging
import re

from pydantic import BaseModel, Field

from . import llm
from .schemas import Category

log = logging.getLogger(__name__)


class FilterGroup(BaseModel):
    key: str = Field(description="Short question label, e.g. 'Capacity (litres)'")
    options: list[str] = Field(default_factory=list, description="4-8 short tappable answers")


class FilterSpec(BaseModel):
    category: Category = "product"
    product_type: str = Field(default="", description="Specific product, e.g. 'Refrigerator'")
    groups: list[FilterGroup] = Field(default_factory=list, description="3-6 relevant questions")
    placeholder: str = Field(default="", description="Hint for a free-text 'anything else?' box")
    show_budget: bool = True


def G(key, *options):
    return FilterGroup(key=key, options=list(options))


BRANDS_APPL = ["LG", "Samsung", "Whirlpool", "Godrej", "Haier", "Bosch", "Panasonic"]
STAR = G("Energy rating", "2 star", "3 star", "4 star", "5 star")

# keyword(s) -> (label, groups). First match wins, so keep specific entries first.
PRODUCT_TYPES: list[tuple[tuple[str, ...], str, list[FilterGroup]]] = [
    (("refrigerator", "fridge", "குளிர்சாதன"), "Refrigerator", [
        G("Brand", *BRANDS_APPL),
        G("Type", "Single door", "Double door", "Triple door", "Side-by-side", "French door", "Mini / bar fridge"),
        G("Capacity", "Up to 200 L", "200–300 L", "300–450 L", "450 L+"),
        STAR,
        G("Technology", "Frost free", "Direct cool", "Inverter compressor", "Convertible", "Smart / Wi-Fi"),
        G("Family size", "1–2 people", "3–4 people", "5+ people"),
    ]),
    (("washing machine", "washer"), "Washing machine", [
        G("Brand", "LG", "Samsung", "IFB", "Bosch", "Whirlpool", "Godrej", "Panasonic"),
        G("Type", "Front load", "Top load", "Semi-automatic", "Washer-dryer"),
        G("Capacity", "6–6.5 kg", "7–7.5 kg", "8–9 kg", "10 kg+"),
        STAR,
        G("Features", "Inverter motor", "Steam wash", "In-built heater", "Wi-Fi"),
    ]),
    (("air conditioner", "ac", "aircon", "split ac", "window ac"), "Air conditioner", [
        G("Brand", "Daikin", "LG", "Voltas", "Samsung", "Blue Star", "Hitachi", "Carrier"),
        G("Type", "Split", "Window", "Portable"),
        G("Capacity", "0.8 ton", "1 ton", "1.5 ton", "2 ton"),
        STAR,
        G("Features", "Inverter", "Wi-Fi", "Copper condenser", "Dust filter"),
    ]),
    (("television", "tv", "smart tv", "தொலைக்காட்சி"), "Television", [
        G("Brand", "Sony", "Samsung", "LG", "Mi", "OnePlus", "TCL", "Hisense"),
        G("Screen size", "32 inch", "43 inch", "50 inch", "55 inch", "65 inch+"),
        G("Resolution", "HD", "Full HD", "4K UHD", "8K"),
        G("Panel", "LED", "QLED", "OLED"),
        G("Smart OS", "Google TV", "Android TV", "WebOS", "Tizen"),
    ]),
    (("laptop", "notebook", "macbook", "மடிக்கணினி"), "Laptop", [
        G("Brand", "Apple", "HP", "Dell", "Lenovo", "Asus", "Acer", "MSI"),
        G("RAM", "8 GB", "16 GB", "32 GB"),
        G("Storage", "256 GB", "512 GB", "1 TB"),
        G("Processor", "Intel i3", "Intel i5", "Intel i7", "AMD Ryzen 5", "AMD Ryzen 7", "Apple M-series"),
        G("Screen size", "13–14 inch", "15–16 inch", "17 inch"),
        G("Usage", "Office / Study", "Gaming", "Coding", "Video editing", "Travel"),
    ]),
    (("mobile phone", "mobile", "phone", "smartphone", "iphone", "கைபேசி", "அலைபேசி"), "Mobile phone", [
        G("Brand", "Apple", "Samsung", "Xiaomi", "OnePlus", "Realme", "Vivo", "Oppo", "Google"),
        G("RAM", "4 GB", "6 GB", "8 GB", "12 GB"),
        G("Storage", "64 GB", "128 GB", "256 GB", "512 GB"),
        G("Camera", "50 MP+", "108 MP+", "Good low-light", "Good selfie"),
        G("Features", "5G", "Fast charging", "Long battery", "AMOLED display"),
    ]),
    (("headphone", "earphone", "earbuds", "airpods", "neckband"), "Headphones / earbuds", [
        G("Brand", "Boat", "Sony", "JBL", "Apple", "Samsung", "OnePlus", "Noise"),
        G("Type", "True wireless", "Neckband", "Over-ear", "Wired"),
        G("Features", "Noise cancellation", "Fast charging", "Water resistant", "Gaming mode"),
        G("Battery life", "Up to 20 h", "20–40 h", "40 h+"),
    ]),
    (("watch", "smartwatch"), "Watch", [
        G("Brand", "Apple", "Samsung", "Noise", "Boat", "Fire-Boltt", "Titan", "Casio"),
        G("Type", "Smartwatch", "Fitness band", "Analog", "Digital"),
        G("For", "Men", "Women", "Kids", "Unisex"),
        G("Features", "Calling", "GPS", "AMOLED", "Long battery", "Water resistant"),
    ]),
    (("microwave", "oven", "otg"), "Microwave oven", [
        G("Brand", "IFB", "LG", "Samsung", "Bajaj", "Whirlpool", "Panasonic"),
        G("Type", "Solid state", "Convection", "Grill", "OTG"),
        G("Capacity", "Up to 20 L", "20–25 L", "25–30 L", "30 L+"),
    ]),
    (("mixer", "grinder", "blender", "juicer"), "Mixer / grinder", [
        G("Brand", "Preethi", "Bajaj", "Philips", "Butterfly", "Sujata", "Prestige"),
        G("Power", "500 W", "750 W", "1000 W+"),
        G("Jars", "2 jars", "3 jars", "4+ jars"),
    ]),
    (("fan", "ceiling fan", "table fan"), "Fan", [
        G("Brand", "Havells", "Crompton", "Usha", "Orient", "Bajaj", "Atomberg"),
        G("Type", "Ceiling", "Table", "Wall", "Pedestal", "Exhaust"),
        G("Features", "BLDC / energy saving", "Remote", "Anti-dust", "Decorative"),
    ]),
    (("camera", "dslr", "mirrorless"), "Camera", [
        G("Brand", "Canon", "Nikon", "Sony", "Fujifilm", "GoPro"),
        G("Type", "DSLR", "Mirrorless", "Point & shoot", "Action camera"),
        G("Usage", "Photography", "Vlogging", "Travel", "Professional"),
    ]),
    (("shoe", "shoes", "sneaker", "sandal", "slipper", "slippers", "chappal", "செருப்பு"), "Footwear", [
        G("Brand", "Nike", "Adidas", "Puma", "Bata", "Skechers", "Woodland"),
        G("For", "Men", "Women", "Kids"),
        G("Type", "Running", "Casual", "Formal", "Sandals", "Slippers"),
        G("Size (UK)", "5", "6", "7", "8", "9", "10", "11"),
        G("Colour", "Black", "White", "Blue", "Grey", "Brown"),
    ]),
    (("sofa", "bed", "mattress", "table", "chair", "wardrobe", "furniture"), "Furniture", [
        G("Material", "Wood", "Metal", "Fabric", "Leather", "Engineered wood"),
        G("Size", "Single", "Double", "Queen", "King", "3-seater", "5-seater"),
        G("Colour", "Brown", "Black", "Grey", "White", "Beige"),
        G("Assembly", "Free installation", "DIY"),
    ]),
]

CATEGORY_DEFAULTS: dict[str, list[FilterGroup]] = {
    "product": [
        G("Brand preference", "Premium brand", "Value brand", "Any"),
        G("Colour", "Black", "White", "Silver", "Blue", "Grey"),
        G("Usage", "Home use", "Office", "Gift", "Travel"),
        G("Must have", "Warranty 2+ yrs", "No-cost EMI", "Free installation", "Easy returns"),
    ],
    "food": [
        G("Diet", "Veg", "Non-veg", "Vegan", "Egg", "Jain"),
        G("Spice level", "Mild", "Medium", "Spicy", "Extra spicy"),
        G("Serves", "1 person", "2 people", "3–4 people", "Party (5+)"),
        G("Meal", "Breakfast", "Lunch", "Snacks", "Dinner"),
        G("Preference", "Fastest delivery", "Highly rated", "Offers / discounts", "Bestseller"),
    ],
    "grocery": [
        G("Pack size", "250 g", "500 g", "1 kg", "5 kg", "10 kg+", "1 L", "5 L"),
        G("Quality", "Organic", "Premium", "Local / farm fresh", "Branded only"),
        G("Delivery", "Under 15 min", "Under 1 hour", "Same day", "Scheduled"),
    ],
    "medicine": [
        G("Form", "Tablet", "Syrup", "Capsule", "Ointment", "Drops"),
        G("Strength", "250 mg", "500 mg", "650 mg", "1 g"),
        G("Pack size", "Strip of 10", "Strip of 15", "Bottle", "Pack of 30"),
        G("Type", "Prescription (Rx)", "Over the counter", "Generic", "Ayurvedic"),
    ],
    "dress": [
        G("For", "Women", "Men", "Kids", "Unisex"),
        G("Size", "XS", "S", "M", "L", "XL", "XXL", "Free size"),
        G("Colour", "Black", "White", "Red", "Blue", "Green", "Pink", "Maroon"),
        G("Fabric", "Cotton", "Silk", "Linen", "Denim", "Georgette"),
        G("Occasion", "Casual", "Formal", "Party", "Wedding", "Festive"),
    ],
}
PLACEHOLDERS = {
    "product": "Anything else? e.g. colour, must-have feature, size of your room…",
    "food": "Anything else? e.g. no onion, extra gravy, less oil…",
    "grocery": "Anything else? e.g. brand, quantity, delivery slot…",
    "medicine": "Anything else? e.g. composition, age group, doctor's advice…",
    "dress": "Anything else? e.g. colour shade, sleeve type, occasion…",
}


def _match_type(text: str):
    low = text.lower()
    words = set(re.findall(r"[\w஀-௿]+", low))
    for keys, label, groups in PRODUCT_TYPES:
        for k in keys:
            if (" " in k and k in low) or k in words or (not k.isascii() and k in low):
                return label, groups
    return None


def _heuristic(query: str) -> FilterSpec:
    u = llm._heuristic_understand(query, "")
    hit = _match_type(f"{query} {u.english_query}")
    if hit:
        label, groups = hit
        return FilterSpec(category="dress" if label == "Footwear" else "product", product_type=label,
                          groups=groups, placeholder=PLACEHOLDERS["product"])
    return FilterSpec(category=u.category, product_type=u.english_query.title(),
                      groups=CATEGORY_DEFAULTS[u.category], placeholder=PLACEHOLDERS[u.category])


def build_filters(query: str) -> FilterSpec:
    query = query.strip()
    if llm.llm_available():
        try:
            from langchain_core.prompts import ChatPromptTemplate

            prompt = ChatPromptTemplate.from_messages([
                ("system",
                 "You help an Indian shopping comparison app decide which questions to ask. First identify exactly what "
                 "the user is searching for (English, Tamil or Tanglish) and its category "
                 "(product | food | grocery | medicine | dress). Then return 3-6 filter questions that matter "
                 "ONLY for that specific item, each with 4-8 short options. Example: refrigerator -> brand, door type, "
                 "capacity in litres, energy star rating, frost-free; NOT RAM or storage. Biryani -> diet, spice, serves. "
                 "Do not include budget or rating (the UI has them). Write in English. "
                 "Set show_budget=false only for things where a rupee budget makes no sense."),
                ("human", "Search: {q}"),
            ])
            out = (prompt | llm._chat().with_structured_output(FilterSpec)).invoke({"q": query})
            if out.groups:
                out.groups = out.groups[:6]
                out.placeholder = out.placeholder or PLACEHOLDERS[out.category]
                return out
        except Exception as exc:
            log.warning("OpenAI filter generation failed, using built-in table: %s", exc)
    return _heuristic(query)


TYPE_EMOJI = {"Refrigerator": "🧊", "Washing machine": "🧺", "Air conditioner": "❄️", "Television": "📺",
              "Laptop": "💻", "Mobile phone": "📱", "Headphones / earbuds": "🎧", "Watch": "⌚",
              "Microwave oven": "🍲", "Mixer / grinder": "🥤", "Fan": "🌀", "Camera": "📷",
              "Footwear": "👟", "Furniture": "🛋️"}


def detect_product(text):
    """(product label, brands for that product) found in free text, else (None, [])."""
    hit = _match_type(text)
    if not hit:
        return None, []
    label, groups = hit
    brands = next((g.options for g in groups if g.key == "Brand"), [])
    return label, brands
