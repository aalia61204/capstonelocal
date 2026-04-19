
# import os
# import time
# import requests
# from datetime import datetime, timedelta
# from typing import Dict, List, Any, Optional, Tuple

# import pandas as pd
# import torch
# from transformers import AutoTokenizer, AutoModelForSequenceClassification
# from dotenv import load_dotenv


# load_dotenv()

# ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
# if not ALPHAVANTAGE_API_KEY:
#     raise ValueError("⚠️ No ALPHAVANTAGE_API_KEY found in .env!")

# FINBERT_MODEL_NAME = "ProsusAI/finbert"
# _tokenizer = AutoTokenizer.from_pretrained(FINBERT_MODEL_NAME)
# _model = AutoModelForSequenceClassification.from_pretrained(FINBERT_MODEL_NAME)

# _device = "cuda" if torch.cuda.is_available() else "cpu"
# _model = _model.to(_device)
# _model.eval()

# LABELS = ["negative", "neutral", "positive"]
# LABEL_TO_NUM = {"positive": 1.0, "neutral": 0.0, "negative": -1.0}

# SOURCE_WEIGHTS = {
#     "Reuters": 1.35,
#     "Bloomberg": 1.35,
#     "The Wall Street Journal": 1.30,
#     "Financial Times": 1.25,
#     "CNBC": 1.15,
#     "Barron's": 1.15,
#     "MarketWatch": 1.10,
#     "__default__": 1.00,
# }

# IMPACT_KEYWORDS = {
#     "earnings": 1.25,
#     "guidance": 1.25,
#     "revenue": 1.15,
#     "profit": 1.15,
#     "margin": 1.15,
#     "sec": 1.25,
#     "lawsuit": 1.20,
#     "antitrust": 1.25,
#     "investigation": 1.20,
#     "downgrade": 1.20,
#     "upgrade": 1.15,
#     "layoffs": 1.15,
#     "acquisition": 1.20,
#     "merger": 1.20,
#     "bankruptcy": 1.30,
# }


# def parse_trade_date(trade_date: str) -> datetime:
#     return datetime.strptime(trade_date, "%Y-%m-%d")


# def get_recent_news(
#     ticker: str,
#     end_date: Optional[datetime] = None,
#     days: int = 7,
#     max_items: int = 200,
#     sleep_on_limit_sec: int = 15,
# ) -> List[Dict[str, Any]]:
#     """
#     Fetch ticker news from Alpha Vantage NEWS_SENTIMENT constrained to:
#     [end_date - days, end_date].

#     Uses Alpha Vantage time filters directly so historical backtests line up
#     with trade_date instead of filtering a generic latest-news feed afterward.
#     """
#     if end_date is None:
#         end_dt = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
#     else:
#         end_dt = end_date.replace(hour=23, minute=59, second=59, microsecond=0)

#     start_dt = end_dt - timedelta(days=days)

#     time_from = start_dt.strftime("%Y%m%dT%H%M")
#     time_to = end_dt.strftime("%Y%m%dT%H%M")

#     url = (
#         "https://www.alphavantage.co/query"
#         f"?function=NEWS_SENTIMENT"
#         f"&tickers={ticker}"
#         f"&time_from={time_from}"
#         f"&time_to={time_to}"
#         f"&sort=LATEST"
#         f"&limit={max_items}"
#         f"&apikey={ALPHAVANTAGE_API_KEY}"
#     )

#     try:
#         r = requests.get(url, timeout=30)
#         r.raise_for_status()
#         data = r.json()
#     except Exception as e:
#         print(f"[sentiment] request failed for {ticker}: {e}")
#         return []

#     if "Note" in data:
#         print(f"[sentiment] Alpha Vantage rate limit hit for {ticker}.")
#         time.sleep(sleep_on_limit_sec)
#         return []

#     if "Information" in data:
#         print(f"[sentiment] Alpha Vantage info response for {ticker}: {data.get('Information')}")
#         return []

#     if "feed" not in data:
#         print(f"[sentiment] No 'feed' in Alpha Vantage response for {ticker}. Keys: {list(data.keys())}")
#         return []

#     news: List[Dict[str, Any]] = []

#     for item in data["feed"]:
#         try:
#             dt = datetime.strptime(item["time_published"], "%Y%m%dT%H%M%S")
#             news.append(
#                 {
#                     "title": item.get("title") or "",
#                     "summary": item.get("summary") or "",
#                     "source": item.get("source") or "",
#                     "time_published": item.get("time_published") or "",
#                     "date": dt.strftime("%Y-%m-%d %H:%M"),
#                     "published_dt": dt,
#                 }
#             )
#         except Exception:
#             continue

#     news.sort(key=lambda x: x["published_dt"], reverse=True)
#     return news


# def finbert_batch(
#     texts: List[str],
#     batch_size: int = 16,
#     max_length: int = 256,
# ) -> List[Dict[str, float]]:
#     results: List[Dict[str, float]] = []
#     cleaned = [t if t else "" for t in texts]

#     for i in range(0, len(cleaned), batch_size):
#         batch = cleaned[i : i + batch_size]
#         enc = _tokenizer(
#             batch,
#             return_tensors="pt",
#             truncation=True,
#             padding=True,
#             max_length=max_length,
#         )
#         enc = {k: v.to(_device) for k, v in enc.items()}

#         with torch.no_grad():
#             logits = _model(**enc).logits
#             probs = torch.softmax(logits, dim=-1).cpu()

#         for p in probs:
#             p_neg, p_neu, p_pos = p.tolist()
#             top_idx = int(torch.argmax(p).item())
#             top_label = LABELS[top_idx]
#             top_prob = float(p[top_idx].item())
#             expected = float(p_pos - p_neg)

#             results.append(
#                 {
#                     "label": top_label,
#                     "top_prob": top_prob,
#                     "expected_score": expected,
#                     "p_negative": float(p_neg),
#                     "p_neutral": float(p_neu),
#                     "p_positive": float(p_pos),
#                 }
#             )

#     return results


# def recency_weight(
#     published_dt: Optional[datetime],
#     now: datetime,
#     half_life_days: float = 3.0,
# ) -> float:
#     if not published_dt:
#         return 1.0
#     age_days = max(0.0, (now - published_dt).total_seconds() / (3600 * 24))
#     return float(0.5 ** (age_days / half_life_days))


# def source_weight(source: str) -> float:
#     if not source:
#         return SOURCE_WEIGHTS["__default__"]
#     if source in SOURCE_WEIGHTS:
#         return SOURCE_WEIGHTS[source]
#     s = source.lower()
#     for k, w in SOURCE_WEIGHTS.items():
#         if k != "__default__" and k.lower() in s:
#             return w
#     return SOURCE_WEIGHTS["__default__"]


# def impact_weight(text: str, cap: float = 1.35) -> float:
#     t = (text or "").lower()
#     w = 1.0
#     for kw, mult in IMPACT_KEYWORDS.items():
#         if kw in t:
#             w = max(w, mult)
#     return min(w, cap)


# def compute_weighted_sentiment(
#     df: pd.DataFrame,
#     now: Optional[datetime] = None,
# ) -> Tuple[float, pd.DataFrame]:
#     if now is None:
#         now = datetime.now()

#     out = df.copy()

#     out["numeric"] = out["label"].map(LABEL_TO_NUM).fillna(0.0)
#     out["base"] = out["numeric"] * out["top_prob"].astype(float)

#     out["w_recency"] = out["published_dt"].apply(lambda dt: recency_weight(dt, now))
#     out["w_source"] = out["source"].apply(source_weight)
#     out["w_impact"] = out["headline"].apply(impact_weight)

#     out["w_total"] = out["w_recency"] * out["w_source"] * out["w_impact"]
#     out["weighted_score"] = out["base"] * out["w_total"]

#     denom = float(out["w_total"].sum())
#     final = float(out["weighted_score"].sum() / denom) if denom > 0 else 0.0
#     return round(final, 3), out


# def summarize_news_with_gemini(
#     llm,
#     ticker: str,
#     trade_date: str,
#     news_items: List[Dict[str, Any]],
#     final_score: float,
#     max_items: int = 30,
# ) -> str:
#     if not news_items:
#         return (
#             f"## {ticker} Sentiment Report\n\n"
#             f"No recent news found for {ticker} in the 7 days up to {trade_date}.\n"
#         )

#     items = news_items[:max_items]
#     lines = []
#     for i, it in enumerate(items, 1):
#         title = (it.get("title") or "").strip().replace("\n", " ")
#         summary = (it.get("summary") or "").strip().replace("\n", " ")
#         source = (it.get("source") or "").strip()
#         date = (it.get("date") or it.get("time_published") or "").strip()
#         summary = summary[:280]
#         lines.append(f"{i}. [{date}] ({source}) {title}\n   Summary: {summary}")

#     prompt = f"""
# You are a financial sentiment analyst. You MUST ONLY use the news items provided below.
# Do NOT browse. Do NOT add facts not present in the items. If evidence is insufficient, say so.

# Context:
# - Ticker: {ticker}
# - Trade date context: {trade_date}
# - News window: 7 calendar days up to and including {trade_date}
# - Quant signal (FinBERT weighted score): {final_score} (range approx -1 to +1)

# Task:
# 1) Provide an overall label: Bullish / Bearish / Mixed / No-signal.
# 2) Summarize the dominant themes in 4-7 bullet points.
# 3) List top 3 bullish drivers and top 3 bearish drivers. For each bullet, cite supporting item numbers like [1], [3].
# 4) Mention uncertainty / limitations (e.g., few items, conflicting headlines).

# Return Markdown with headings.

# News items:
# {chr(10).join(lines)}
# """.strip()

#     resp = llm.generate_content(prompt)
#     return resp.text if hasattr(resp, "text") else str(resp)


# def create_sentiment_analyst(llm):
#     def sentiment_analyst_node(state: Dict[str, Any]) -> Dict[str, Any]:
#         ticker = state.get("company_of_interest", "").strip()
#         trade_date = state.get("trade_date", "").strip()

#         if not ticker:
#             report = "No ticker provided in `company_of_interest`."
#             return {"sentiment_report": report, "sentiment_score": 0.0, "csv_path": ""}

#         if not trade_date:
#             report = "No trade date provided in `trade_date`."
#             return {"sentiment_report": report, "sentiment_score": 0.0, "csv_path": ""}

#         try:
#             trade_dt = parse_trade_date(trade_date)
#         except ValueError:
#             report = f"Invalid trade_date format: {trade_date}. Expected YYYY-MM-DD."
#             return {"sentiment_report": report, "sentiment_score": 0.0, "csv_path": ""}

#         news = get_recent_news(
#             ticker=ticker,
#             end_date=trade_dt,
#             days=7,
#             max_items=200,
#         )

#         print(f"[sentiment] ticker={ticker} trade_date={trade_date} news_count={len(news)}")
#         if news:
#             print(f"[sentiment] newest={news[0]['date']} oldest={news[-1]['date']}")

#         if not news:
#             report = (
#                 f"## {ticker} Sentiment Report\n\n"
#                 f"No recent news found in the 7 days up to {trade_date}."
#             )
#             return {
#                 "sentiment_report": report,
#                 "sentiment_score": 0.0,
#                 "csv_path": "",
#             }

#         texts = [(n["title"] + " " + n["summary"]).strip() for n in news]
#         fb = finbert_batch(texts)

#         rows = []
#         for item, s in zip(news, fb):
#             rows.append(
#                 {
#                     "ticker": ticker,
#                     "trade_date": trade_date,
#                     "date": item["date"],
#                     "source": item["source"],
#                     "headline": item["title"],
#                     "summary": item["summary"],
#                     "time_published": item["time_published"],
#                     "published_dt": item["published_dt"],
#                     "label": s["label"],
#                     "top_prob": round(s["top_prob"], 4),
#                     "expected_score": round(s["expected_score"], 4),
#                     "p_negative": round(s["p_negative"], 4),
#                     "p_neutral": round(s["p_neutral"], 4),
#                     "p_positive": round(s["p_positive"], 4),
#                 }
#             )

#         df = pd.DataFrame(rows)

#         final_score, df_w = compute_weighted_sentiment(df, now=trade_dt)

#         os.makedirs("reports", exist_ok=True)
#         csv_path = f"reports/sentiment_scored_{ticker}_{trade_date}.csv"

#         df_to_save = df_w.copy()
#         df_to_save["published_dt"] = df_to_save["published_dt"].astype(str)
#         df_to_save.to_csv(csv_path, index=False)

#         report_md = summarize_news_with_gemini(
#             llm=llm,
#             ticker=ticker,
#             trade_date=trade_date,
#             news_items=news,
#             final_score=final_score,
#         )

#         report_md = (
#             f"{report_md}\n\n"
#             f"---\n\n"
#             f"## Quant Appendix\n\n"
#             f"- Final weighted sentiment score: **{final_score}**\n"
#             f"- News window end date: **{trade_date}**\n"
#             f"- Saved per-article scoring to: `{csv_path}`\n"
#             f"- Number of articles scored: **{len(df_w)}**\n"
#         )

#         return {
#             "sentiment_report": report_md,
#             "sentiment_score": final_score,
#             "csv_path": csv_path,
#         }

#     return 
import os
import time
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple

import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from dotenv import load_dotenv


load_dotenv()

ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
if not ALPHAVANTAGE_API_KEY:
    raise ValueError("⚠️ No ALPHAVANTAGE_API_KEY found in .env!")

FINBERT_MODEL_NAME = "ProsusAI/finbert"
_tokenizer = AutoTokenizer.from_pretrained(FINBERT_MODEL_NAME)
_model = AutoModelForSequenceClassification.from_pretrained(FINBERT_MODEL_NAME)

_device = "cuda" if torch.cuda.is_available() else "cpu"
_model = _model.to(_device)
_model.eval()

LABELS = ["negative", "neutral", "positive"]

SOURCE_WEIGHTS = {
    "Reuters": 1.35,
    "Bloomberg": 1.35,
    "The Wall Street Journal": 1.30,
    "Financial Times": 1.25,
    "CNBC": 1.15,
    "Barron's": 1.15,
    "MarketWatch": 1.10,
    "__default__": 1.00,
}

IMPACT_KEYWORDS = {
    "earnings": 1.25,
    "guidance": 1.25,
    "revenue": 1.15,
    "profit": 1.15,
    "margin": 1.15,
    "sec": 1.25,
    "lawsuit": 1.20,
    "antitrust": 1.25,
    "investigation": 1.20,
    "downgrade": 1.20,
    "upgrade": 1.15,
    "layoffs": 1.15,
    "acquisition": 1.20,
    "merger": 1.20,
    "bankruptcy": 1.30,
}


def parse_trade_date(trade_date: str) -> datetime:
    return datetime.strptime(trade_date, "%Y-%m-%d")


def get_recent_news(
    ticker: str,
    end_date: Optional[datetime] = None,
    days: int = 7,
    max_items: int = 200,
    sleep_on_limit_sec: int = 15,
) -> List[Dict[str, Any]]:
    """
    Fetch ticker news from Alpha Vantage NEWS_SENTIMENT constrained to:
    [end_date - days, end_date].
    """
    if end_date is None:
        end_dt = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
    else:
        end_dt = end_date.replace(hour=23, minute=59, second=59, microsecond=0)

    start_dt = end_dt - timedelta(days=days)

    time_from = start_dt.strftime("%Y%m%dT%H%M")
    time_to = end_dt.strftime("%Y%m%dT%H%M")

    url = (
        "https://www.alphavantage.co/query"
        f"?function=NEWS_SENTIMENT"
        f"&tickers={ticker}"
        f"&time_from={time_from}"
        f"&time_to={time_to}"
        f"&sort=LATEST"
        f"&limit={max_items}"
        f"&apikey={ALPHAVANTAGE_API_KEY}"
    )

    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"[sentiment] request failed for {ticker}: {e}")
        return []

    if "Note" in data:
        print(f"[sentiment] Alpha Vantage rate limit hit for {ticker}.")
        time.sleep(sleep_on_limit_sec)
        return []

    if "Information" in data:
        print(f"[sentiment] Alpha Vantage info response for {ticker}: {data.get('Information')}")
        return []

    if "feed" not in data:
        print(f"[sentiment] No 'feed' in Alpha Vantage response for {ticker}. Keys: {list(data.keys())}")
        return []

    news: List[Dict[str, Any]] = []

    for item in data["feed"]:
        try:
            dt = datetime.strptime(item["time_published"], "%Y%m%dT%H%M%S")
            news.append(
                {
                    "title": item.get("title") or "",
                    "summary": item.get("summary") or "",
                    "source": item.get("source") or "",
                    "time_published": item.get("time_published") or "",
                    "date": dt.strftime("%Y-%m-%d %H:%M"),
                    "published_dt": dt,
                }
            )
        except Exception:
            continue

    news.sort(key=lambda x: x["published_dt"], reverse=True)
    return news


def finbert_batch(
    texts: List[str],
    batch_size: int = 16,
    max_length: int = 256,
) -> List[Dict[str, float]]:
    results: List[Dict[str, float]] = []
    cleaned = [t if t else "" for t in texts]

    for i in range(0, len(cleaned), batch_size):
        batch = cleaned[i : i + batch_size]
        enc = _tokenizer(
            batch,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=max_length,
        )
        enc = {k: v.to(_device) for k, v in enc.items()}

        with torch.no_grad():
            logits = _model(**enc).logits
            probs = torch.softmax(logits, dim=-1).cpu()

        for p in probs:
            p_neg, p_neu, p_pos = p.tolist()
            top_idx = int(torch.argmax(p).item())
            top_label = LABELS[top_idx]
            top_prob = float(p[top_idx].item())
            expected = float(p_pos - p_neg)

            results.append(
                {
                    "label": top_label,
                    "top_prob": top_prob,
                    "expected_score": expected,
                    "p_negative": float(p_neg),
                    "p_neutral": float(p_neu),
                    "p_positive": float(p_pos),
                }
            )

    return results


def recency_weight(
    published_dt: Optional[datetime],
    now: datetime,
    half_life_days: float = 3.0,
) -> float:
    if not published_dt:
        return 1.0
    age_days = max(0.0, (now - published_dt).total_seconds() / (3600 * 24))
    return float(0.5 ** (age_days / half_life_days))


def source_weight(source: str) -> float:
    if not source:
        return SOURCE_WEIGHTS["__default__"]
    if source in SOURCE_WEIGHTS:
        return SOURCE_WEIGHTS[source]
    s = source.lower()
    for k, w in SOURCE_WEIGHTS.items():
        if k != "__default__" and k.lower() in s:
            return w
    return SOURCE_WEIGHTS["__default__"]


def impact_weight(text: str, cap: float = 1.35) -> float:
    t = (text or "").lower()
    w = 1.0
    for kw, mult in IMPACT_KEYWORDS.items():
        if kw in t:
            w = max(w, mult)
    return min(w, cap)


def sentiment_label_to_direction(label: str) -> int:
    label = (label or "").lower()
    if label == "positive":
        return 1
    if label == "negative":
        return -1
    return 0


def classify_sentiment_signal(score: float) -> str:
    """
    Thresholds are intentionally tighter than 0.3 because real FinBERT
    aggregate scores are usually compressed near zero.
    Tune these later using backtests.
    """
    if score >= 0.08:
        return "BUY"
    if score <= -0.08:
        return "SELL"
    return "HOLD"


def compute_weighted_sentiment(
    df: pd.DataFrame,
    now: Optional[datetime] = None,
) -> Tuple[float, float, float, pd.DataFrame]:
    """
    Returns:
      calibrated_score, raw_score, breadth_score, dataframe_with_weights

    raw_score:
      weighted average of expected_score = p_positive - p_negative

    breadth_score:
      weighted average of article direction:
      +1 for positive, -1 for negative, 0 for neutral

    calibrated_score:
      blend of raw_score and breadth_score to reduce weak-negative bias
      and make outputs more directional.
    """
    if now is None:
        now = datetime.now()

    out = df.copy()

    out["base"] = out["expected_score"].astype(float)
    out["direction"] = out["label"].apply(sentiment_label_to_direction)

    out["w_recency"] = out["published_dt"].apply(lambda dt: recency_weight(dt, now))
    out["w_source"] = out["source"].apply(source_weight)
    out["w_impact"] = out["headline"].apply(impact_weight)

    out["w_total"] = out["w_recency"] * out["w_source"] * out["w_impact"]

    denom = float(out["w_total"].sum())
    if denom <= 0:
        return 0.0, 0.0, 0.0, out

    out["weighted_score"] = out["base"] * out["w_total"]
    out["weighted_direction"] = out["direction"] * out["w_total"]

    raw_score = float(out["weighted_score"].sum() / denom)
    breadth_score = float(out["weighted_direction"].sum() / denom)

    calibrated_score = (0.7 * raw_score) + (0.3 * breadth_score)

    return round(calibrated_score, 3), round(raw_score, 3), round(breadth_score, 3), out


def summarize_news_with_gemini(
    llm,
    ticker: str,
    trade_date: str,
    news_items: List[Dict[str, Any]],
    final_score: float,
    sentiment_signal: str,
    max_items: int = 30,
) -> str:
    if not news_items:
        return (
            f"## {ticker} Sentiment Report\n\n"
            f"No recent news found for {ticker} in the 7 days up to {trade_date}.\n"
        )

    items = news_items[:max_items]
    lines = []
    for i, it in enumerate(items, 1):
        title = (it.get("title") or "").strip().replace("\n", " ")
        summary = (it.get("summary") or "").strip().replace("\n", " ")
        source = (it.get("source") or "").strip()
        date = (it.get("date") or it.get("time_published") or "").strip()
        summary = summary[:280]
        lines.append(f"{i}. [{date}] ({source}) {title}\n   Summary: {summary}")

    prompt = f"""
You are a financial sentiment analyst. You MUST ONLY use the news items provided below.
Do NOT browse. Do NOT add facts not present in the items. If evidence is insufficient, say so.

Context:
- Ticker: {ticker}
- Trade date context: {trade_date}
- News window: 7 calendar days up to and including {trade_date}
- Quant signal (calibrated sentiment score): {final_score} (range approx -1 to +1)
- Signal bucket: {sentiment_signal}

Task:
1) Provide an overall label: Bullish / Bearish / Mixed / No-signal.
2) Summarize the dominant themes in 4-7 bullet points.
3) List top 3 bullish drivers and top 3 bearish drivers. For each bullet, cite supporting item numbers like [1], [3].
4) Mention uncertainty / limitations (e.g., few items, conflicting headlines).
5) Briefly explain whether the article mix supports a BUY, HOLD, or SELL sentiment stance.

Return Markdown with headings.

News items:
{chr(10).join(lines)}
""".strip()

    resp = llm.generate_content(prompt)
    return resp.text if hasattr(resp, "text") else str(resp)


def create_sentiment_analyst(llm):
    def sentiment_analyst_node(state: Dict[str, Any]) -> Dict[str, Any]:
        ticker = state.get("company_of_interest", "").strip()
        trade_date = state.get("trade_date", "").strip()

        if not ticker:
            report = "No ticker provided in `company_of_interest`."
            return {
                "sentiment_report": report,
                "sentiment_score": 0.0,
                "sentiment_signal": "HOLD",
                "csv_path": "",
            }

        if not trade_date:
            report = "No trade date provided in `trade_date`."
            return {
                "sentiment_report": report,
                "sentiment_score": 0.0,
                "sentiment_signal": "HOLD",
                "csv_path": "",
            }

        try:
            trade_dt = parse_trade_date(trade_date)
        except ValueError:
            report = f"Invalid trade_date format: {trade_date}. Expected YYYY-MM-DD."
            return {
                "sentiment_report": report,
                "sentiment_score": 0.0,
                "sentiment_signal": "HOLD",
                "csv_path": "",
            }

        news = get_recent_news(
            ticker=ticker,
            end_date=trade_dt,
            days=7,
            max_items=200,
        )

        print(f"[sentiment] ticker={ticker} trade_date={trade_date} news_count={len(news)}")
        if news:
            print(f"[sentiment] newest={news[0]['date']} oldest={news[-1]['date']}")

        if not news:
            report = (
                f"## {ticker} Sentiment Report\n\n"
                f"No recent news found in the 7 days up to {trade_date}."
            )
            return {
                "sentiment_report": report,
                "sentiment_score": 0.0,
                "sentiment_signal": "HOLD",
                "csv_path": "",
            }

        texts = [(n["title"] + " " + n["summary"]).strip() for n in news]
        fb = finbert_batch(texts)

        rows = []
        for item, s in zip(news, fb):
            rows.append(
                {
                    "ticker": ticker,
                    "trade_date": trade_date,
                    "date": item["date"],
                    "source": item["source"],
                    "headline": item["title"],
                    "summary": item["summary"],
                    "time_published": item["time_published"],
                    "published_dt": item["published_dt"],
                    "label": s["label"],
                    "top_prob": round(s["top_prob"], 4),
                    "expected_score": round(s["expected_score"], 4),
                    "p_negative": round(s["p_negative"], 4),
                    "p_neutral": round(s["p_neutral"], 4),
                    "p_positive": round(s["p_positive"], 4),
                }
            )

        df = pd.DataFrame(rows)

        final_score, raw_score, breadth_score, df_w = compute_weighted_sentiment(df, now=trade_dt)
        sentiment_signal = classify_sentiment_signal(final_score)

        os.makedirs("reports", exist_ok=True)
        csv_path = f"reports/sentiment_scored_{ticker}_{trade_date}.csv"

        df_to_save = df_w.copy()
        df_to_save["published_dt"] = df_to_save["published_dt"].astype(str)
        df_to_save.to_csv(csv_path, index=False)

        report_md = summarize_news_with_gemini(
            llm=llm,
            ticker=ticker,
            trade_date=trade_date,
            news_items=news,
            final_score=final_score,
            sentiment_signal=sentiment_signal,
        )

        report_md = (
            f"{report_md}\n\n"
            f"---\n\n"
            f"## Quant Appendix\n\n"
            f"- Calibrated sentiment score: **{final_score}**\n"
            f"- Raw weighted sentiment score: **{raw_score}**\n"
            f"- Sentiment breadth score: **{breadth_score}**\n"
            f"- Sentiment trading signal: **{sentiment_signal}**\n"
            f"- News window end date: **{trade_date}**\n"
            f"- Saved per-article scoring to: `{csv_path}`\n"
            f"- Number of articles scored: **{len(df_w)}**\n"
        )

        print(
            f"[sentiment] {ticker} {trade_date} | "
            f"raw={raw_score} breadth={breadth_score} calibrated={final_score} "
            f"signal={sentiment_signal}"
        )

        return {
            "sentiment_report": report_md,
            "sentiment_score": final_score,
            "sentiment_signal": sentiment_signal,
            "csv_path": csv_path,
        }

    return sentiment_analyst_node