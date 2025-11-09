# import google.generativeai as genai
# from dotenv import load_dotenv
# import sys, os
# sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
# from utils.agent_tools.sentiment_data_tools import get_recent_news


# # Load environment variables
# load_dotenv()
# genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# def create_sentiment_analyst(llm):
#     def sentiment_analyst_node(state):
#         company = state["company_of_interest"]
#         current_date = state["trade_date"]

#         # 1️) Fetch recent company news
#         news_data = get_recent_news(company, days=7)

#         # 2️) Build prompt
#         prompt_text = f"""
#         You are a financial sentiment analyst.
#         Analyze recent financial news for {company} up to {current_date}.
#         Here is the news data (each item includes headline, date, and snippet):

#         {news_data}

#         Please:
#         - Classify each headline as Positive, Negative, or Neutral.
#         - Consider how recent the article is (more recent = more important).
#         - Identify key drivers of sentiment (earnings, innovation, layoffs, lawsuits, etc.).
#         - Compute an overall sentiment index (-1 to +1) and provide justification.
#         - Write a summary paragraph + Markdown table of headlines, sentiment, and reasoning.
#         """

#         # 3️) Run Gemini
#         result = llm.generate_content(prompt_text)
#         report = result.text if result and hasattr(result, "text") else ""

#         return {
#             "messages": [prompt_text, report],
#             "sentiment_report": report,
#         }

#     return sentiment_analyst_node

# -------------------------------------------------------------
# Fetch news from Alpha Vantage and classify sentiment with FinBERT
# -------------------------------------------------------------
# -------------------------------------------------------------
# Fetch news from Alpha Vantage and classify sentiment with FinBERT
# Save results as a CSV file inside ./reports/
# -------------------------------------------------------------
# -------------------------------------------------------------
# AlphaVantage + FinBERT Sentiment Analyzer
# Saves clean CSVs with readable article dates and aligned output
# -------------------------------------------------------------
import os
import requests
from datetime import datetime, timedelta
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from dotenv import load_dotenv
from tabulate import tabulate   # for pretty printing in terminal

# 1️⃣ Load key
load_dotenv()
API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
if not API_KEY:
    raise ValueError("⚠️ No ALPHAVANTAGE_API_KEY found in .env!")

# 2️⃣ FinBERT setup
tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")

def finbert_sentiment(text):
    """Run FinBERT classification."""
    if not text:
        return "neutral", 0.0
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
        labels = ["negative", "neutral", "positive"]
        label = labels[torch.argmax(probs)]
        score = probs[0][torch.argmax(probs)].item()
    return label, score

# 3️⃣ Fetch Alpha Vantage news
def get_recent_news(ticker, days=7):
    url = f"https://www.alphavantage.co/query?function=NEWS_SENTIMENT&tickers={ticker}&apikey={API_KEY}"
    r = requests.get(url)
    data = r.json()
    if "feed" not in data:
        print(f"⚠️ No news found for {ticker}.")
        return []

    cutoff = datetime.now() - timedelta(days=days)
    recent = []
    for item in data["feed"]:
        try:
            dt = datetime.strptime(item["time_published"], "%Y%m%dT%H%M%S")
            if dt >= cutoff:
                recent.append({
                    "title": item.get("title"),
                    "summary": item.get("summary", ""),
                    "time_published": item["time_published"],
                    "date": dt.strftime("%Y-%m-%d %H:%M"),   # 👈 readable date
                    "source": item.get("source")
                })
        except Exception:
            continue
    return recent

# 4️⃣ Full analysis pipeline
def analyze_ticker(ticker):
    news = get_recent_news(ticker)
    if not news:
        return

    rows = []
    for item in news:
        label, score = finbert_sentiment(item["title"])
        rows.append({
            "ticker": ticker,
            "headline": item["title"],
            "label": label,
            "score": round(score, 3),
            "date": item["date"],                     # 👈 added human-readable date
            "time_published": item["time_published"]
        })

    df = pd.DataFrame(rows)
    df["numeric"] = df["label"].map({"positive": 1, "neutral": 0, "negative": -1})
    df["weighted"] = df["numeric"] * df["score"]
    mean_sentiment = round(df["weighted"].mean(), 3)

    # 🗂 Save CSV in column form (comma-separated but tabular when opened)
    os.makedirs("reports", exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    path = f"reports/finbert_sentiment_{ticker}_{date_str}.csv"
    df.to_csv(path, index=False)

    # 🖥 Print nicely aligned table in terminal
    print(f"\n📊 {ticker} — Average Sentiment Index: {mean_sentiment}")
    print(tabulate(df[["date", "headline", "label", "score"]].head(10),
                   headers="keys", tablefmt="github", showindex=False))
    print(f"✅ Saved detailed results to {path}")


# 5️⃣ Run for chosen tickers
if __name__ == "__main__":
    for ticker in ["AAPL", "TSLA", "NVDA"]:
        analyze_ticker(ticker)
