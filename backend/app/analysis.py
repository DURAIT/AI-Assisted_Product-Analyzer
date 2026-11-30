"""Pandas-based scoring, comparison and chart data."""
import numpy as np
import pandas as pd

from .schemas import Listing, NameValue, PlatformStat, Recommendation, ScoredListing

POS = {"excellent", "great", "happy", "worth", "perfect", "better", "fresh", "tasty", "reliable",
       "recommended", "fast", "good", "love", "best", "premium"}
NEG = {"disappointed", "poor", "late", "damaged", "bad", "stopped", "not", "worst", "broken", "slow"}
WEIGHTS = {"rating": 0.30, "price": 0.30, "popularity": 0.15, "sentiment": 0.15, "availability": 0.10}


def _sentiment(listing: Listing) -> float:
    if not listing.reviews:
        return listing.rating / 5 if listing.rating else 0.5
    scores = []
    for r in listing.reviews:
        words = {w.strip(".,!").lower() for w in r.text.split()}
        lex = 0.5 + 0.15 * (len(words & POS) - len(words & NEG))
        scores.append(0.5 * min(max(lex, 0), 1) + 0.5 * r.rating / 5)
    return float(np.mean(scores))


def _minmax(s: pd.Series) -> pd.Series:
    span = s.max() - s.min()
    return pd.Series(0.5, index=s.index) if span == 0 else (s - s.min()) / span


def to_frame(listings: list[Listing]) -> pd.DataFrame:
    df = pd.DataFrame([l.model_dump() for l in listings])
    df["sentiment"] = [_sentiment(l) for l in listings]
    return df


def score(listings: list[Listing]) -> list[ScoredListing]:
    if not listings:
        return []
    df = to_frame(listings)
    price_s = 1 - _minmax(df["price"])
    pop_s = _minmax(np.log1p(df["review_count"]))
    speed = 1 - _minmax(df["delivery_minutes"].astype(float)) * 0.5
    avail_s = np.where(df["in_stock"], speed, 0.0)
    df["score"] = 100 * (
        WEIGHTS["rating"] * df["rating"] / 5 + WEIGHTS["price"] * price_s
        + WEIGHTS["popularity"] * pop_s + WEIGHTS["sentiment"] * df["sentiment"]
        + WEIGHTS["availability"] * avail_s
    )
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    out = []
    for i, l in enumerate(listings_in_order(df, listings)):
        row = df.iloc[i]
        out.append(ScoredListing(**l.model_dump(), rank=int(row["rank"]), score=round(float(row["score"]), 1),
                                 sentiment=round(float(row["sentiment"]), 2)))
    return out


def listings_in_order(df: pd.DataFrame, listings: list[Listing]) -> list[Listing]:
    """Re-create the listing order after sorting df (df keeps title+platform as the key)."""
    lookup = {(l.platform, l.title, l.price): l for l in listings}
    return [lookup[(r.platform, r.title, r.price)] for r in df.itertuples()]


def recommend(scored: list[ScoredListing]) -> Recommendation:
    avail = [s for s in scored if s.in_stock] or scored
    if not avail:
        return Recommendation()
    best = max(avail, key=lambda s: s.score)
    cheapest = min(avail, key=lambda s: s.price)
    top_rated = max(avail, key=lambda s: (s.rating, s.review_count))
    value = max(avail, key=lambda s: s.score / max(s.price, 1))
    best.tag = "Best overall"
    for s, tag in ((value, "Best value"), (cheapest, "Cheapest"), (top_rated, "Top rated")):
        if not s.tag:
            s.tag = tag
    return Recommendation(best_overall=best, best_value=value, cheapest=cheapest, top_rated=top_rated)


def platform_stats(scored: list[ScoredListing]) -> list[PlatformStat]:
    df = pd.DataFrame([s.model_dump(include={"platform", "price", "rating", "review_count", "score", "source"})
                       for s in scored])
    g = df.groupby("platform").agg(avg_price=("price", "mean"), avg_rating=("rating", "mean"),
                                   total_reviews=("review_count", "sum"), avg_score=("score", "mean"),
                                   source=("source", "first")).reset_index()
    return [PlatformStat(platform=r.platform, avg_price=round(r.avg_price, 0), avg_rating=round(r.avg_rating, 2),
                         total_reviews=int(r.total_reviews), avg_score=round(r.avg_score, 1), source=r.source)
            for r in g.itertuples()]


def brand_share(scored: list[ScoredListing]) -> list[NameValue]:
    counts = pd.Series([s.brand for s in scored]).value_counts()
    return [NameValue(name=k, value=int(v)) for k, v in counts.items()]


def rating_distribution(scored: list[ScoredListing]) -> list[NameValue]:
    stars = pd.Series([r.rating for s in scored for r in s.reviews])
    counts = stars.value_counts().reindex(range(1, 6), fill_value=0)
    return [NameValue(name=f"{k}★", value=int(v)) for k, v in counts.items()]


def price_trend(scored: list[ScoredListing]) -> list[dict]:
    rows = []
    for s in scored:
        for w, p in enumerate(s.price_history):
            rows.append({"platform": s.platform, "week": w, "price": p})
    if not rows:
        return []
    pivot = pd.DataFrame(rows).pivot_table(index="week", columns="platform", values="price", aggfunc="mean").round(0)
    n = pivot.index.max()
    pivot.index = [f"W-{n - w}" if w != n else "Now" for w in pivot.index]
    return pivot.reset_index(names="week").to_dict(orient="records")
