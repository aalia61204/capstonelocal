import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()

def get_recent_news(company, days=7):
    """Fetch recent financial news for the given company using AlphaVantage."""
    API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")  # ✅ moved inside the function

    if not API_KEY:
        return "⚠️ No ALPHAVANTAGE_API_KEY set."

    url = f"https://www.alphavantage.co/query?function=NEWS_SENTIMENT&tickers={company}&apikey={API_KEY}"
    response = requests.get(url)
    data = response.json()

    if "feed" not in data:
        return "No recent news found."

    cutoff = datetime.now() - timedelta(days=days)
    recent = [
        {
            "title": item.get("title"),
            "summary": item.get("summary", ""),
            "time_published": item.get("time_published"),
            "source": item.get("source"),
        }
        for item in data["feed"]
        if datetime.strptime(item["time_published"][:8], "%Y%m%d") >= cutoff
    ]

    # Return a list of dictionaries (for FinBERT & Gemini)
    return recent
