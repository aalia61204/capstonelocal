import requests
import os
from datetime import datetime, timedelta

API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")

def get_recent_news(company, days=7):
    """Fetch recent financial news for the given company using AlphaVantage."""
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

    # Format text for Gemini
    formatted = "\n".join(
        [f"- {n['title']} ({n['time_published']}) – {n['summary']}" for n in recent]
    )
    return formatted or "No recent news within time window."
