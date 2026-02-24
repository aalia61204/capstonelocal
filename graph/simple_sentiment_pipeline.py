import os
import sys
from pathlib import Path
from dotenv import load_dotenv
#import google.generativeai as genai
from langchain.messages import HumanMessage
from langgraph.graph import StateGraph, START, END, add_messages
from typing import TypedDict, Annotated
import requests

# Ensure the project root (Capstone/) is always in the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from agents.analysts.sentiment_analyst import create_sentiment_analyst

# Setup paths (Capstone/ as Path)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure environment
load_dotenv()
#GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
#if not GOOGLE_API_KEY:
 #   raise ValueError("⚠️ No GOOGLE_API_KEY found in .env!")
#genai.configure(api_key=GOOGLE_API_KEY)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("⚠️ No OPENROUTER_API_KEY found in .env!")

# Define state
class SentimentState(TypedDict):
    messages: Annotated[list, add_messages]
    trade_date: str
    company_of_interest: str
    sentiment_report: str
    sentiment_score: float
    csv_path: str

# Model
#model = genai.GenerativeModel("gemini-2.5-flash")
class OpenRouterLLM:
    def __init__(self, model: str = "openai/gpt-4o-mini"):
        self.model = model

    def generate_content(self, prompt: str):
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        }
        r = requests.post(url, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]

        # mimic Gemini response: object with .text
        class Resp:
            def __init__(self, t): self.text = t
        return Resp(text)

model = OpenRouterLLM("openai/gpt-4o-mini")
# Agent node
sentiment_analyst_node = create_sentiment_analyst(model)

# Build LangGraph workflow
agent_builder = StateGraph(SentimentState)
agent_builder.add_node("llm_call", sentiment_analyst_node)
agent_builder.add_edge(START, "llm_call")
agent_builder.add_edge("llm_call", END)
agent = agent_builder.compile()

# Run
if __name__ == "__main__":
    from datetime import datetime

    initial_state: SentimentState = {
        "messages": [HumanMessage(content="Analyze sentiment for Apple Inc.")],
        "trade_date": "2025-10-28",
        "company_of_interest": "AAPL",
        "sentiment_report": "",
        "sentiment_score": 0.0,
        "csv_path": "",
    }

    print("Running sentiment analysis...")
    result = agent.invoke(initial_state)

    # Save report
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)

    ticker = initial_state["company_of_interest"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Include score in filename for quick scanning (optional)
    score = result.get("sentiment_score", 0.0)
    report_filename = f"{ticker}_sentiment_report_{timestamp}_score_{score}.md"
    report_path = reports_dir / report_filename

    # Optional: also write the CSV path into the report header if present
    csv_path = result.get("csv_path", "")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Sentiment Analysis Report: {ticker}\n\n")
        f.write(f"**Trade date context:** {initial_state['trade_date']}\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Final weighted sentiment score:** {score}\n")
        if csv_path:
            f.write(f"**Scored CSV:** `{csv_path}`\n")
        f.write("\n---\n\n")
        f.write(result.get("sentiment_report", "No sentiment report generated."))

    print(f"\n✓ Sentiment report saved to: {report_path}")
    if csv_path:
        print(f"✓ Scored CSV saved to: {csv_path}")
    print(f"✓ Final weighted sentiment score: {score}")
