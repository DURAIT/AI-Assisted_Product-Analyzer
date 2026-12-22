import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("DATA_DIR", str(Path(__file__).resolve().parent / "_data"))

from app import pipeline  # noqa: E402
from app.schemas import AnalyzeRequest  # noqa: E402


def test_vague_query_asks_questions():
    r = pipeline.run(AnalyzeRequest(query="laptop", delivery_location="Chennai"))
    assert r.status == "needs_clarification" and r.understanding.questions


def test_tanglish_food_query():
    r = pipeline.run(AnalyzeRequest(query="enakku nalla biryani venum under 300", delivery_location="Coimbatore"))
    assert r.understanding.language == "tanglish"
    assert r.understanding.category == "food"
    assert r.status == "complete"
    assert {l.platform for l in r.listings} <= {"zomato", "swiggy"}


def test_tamil_script_and_csv():
    r = pipeline.run(AnalyzeRequest(query="மடிக்கணினி 50000 ரூபாய்", skip_clarification=True, delivery_location="600001"))
    assert r.understanding.language == "tamil"
    assert r.status == "complete" and r.listings and r.csv_url
    assert r.recommendation.best_overall.rank == 1
    assert r.price_trend and r.platform_stats
    assert r.deal_score is not None


def test_vendor_and_delivery_date():
    r = pipeline.run(AnalyzeRequest(query="biryani", skip_clarification=True, delivery_location="Anna Nagar, Chennai"))
    assert r.delivery_location == "Anna Nagar, Chennai"
    for l in r.listings:
        assert l.vendor_name and l.vendor_location and l.delivery_date
        assert "Chennai" in l.vendor_location


def test_medicine_and_dress_categories_have_links_and_images():
    from app.providers.demo import DemoProvider
    from app.schemas import QueryUnderstanding

    for cat, platform in (("medicine", "pharmeasy"), ("dress", "myntra"), ("grocery", "zepto")):
        q = QueryUnderstanding(english_query="test item", category=cat)
        for l in DemoProvider().fetch(platform, q, "Chennai"):
            assert l.url.startswith("https://") and l.image_url


def test_all_five_categories_complete():
    cases = [
        ("samsung galaxy phone 128gb", "product", {"amazon", "flipkart", "google"}),
        ("chicken biryani under 400", "food", {"zomato", "swiggy"}),
        ("organic toor dal 1kg", "grocery", {"zepto", "blinkit", "swiggy", "amazon", "flipkart", "google"}),
        ("dolo 650 tablet", "medicine", {"pharmeasy", "1mg", "apollo", "amazon", "google"}),
        ("cotton kurta for women", "dress", {"myntra", "ajio", "amazon", "flipkart", "google"}),
    ]
    for query, category, platforms in cases:
        r = pipeline.run(AnalyzeRequest(query=query, skip_clarification=True, delivery_location="Chennai"))
        assert r.status == "complete", query
        assert r.understanding.category == category, (query, r.understanding.category)
        assert {l.platform for l in r.listings} <= platforms
        assert r.listings
