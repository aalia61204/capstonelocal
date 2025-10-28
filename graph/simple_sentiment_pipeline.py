import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai
from langchain.messages import HumanMessage
from langgraph.graph import StateGraph, START, END, add_messages
from typing import Literal, TypedDict, Annotated

import sys, os
# Ensure the project root (Capstone/) is always in the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from agents.analysts.sentiment_analyst import create_sentiment_analyst

# Setup paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure environment
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Define state
class SentimentState(TypedDict):
    messages: Annotated[list, add_messages]
    trade_date: str
    company_of_interest: str
    sentiment_report: str

# Model
model = genai.GenerativeModel("gemini-2.5-flash")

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

    initial_state = {
        "messages": [HumanMessage(content="Analyze sentiment for Apple Inc.")],
        "trade_date": "2025-10-28",
        "company_of_interest": "AAPL",
        "sentiment_report": "",
    }

    print("Running sentiment analysis...")
    result = agent.invoke(initial_state)

    # Save report
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)

    ticker = initial_state["company_of_interest"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"{ticker}_sentiment_report_{timestamp}.md"
    report_path = reports_dir / report_filename

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Sentiment Analysis Report: {ticker}\n\n")
        f.write(f"**Date:** {initial_state['trade_date']}\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")
        f.write(result.get("sentiment_report", "No sentiment report generated."))

    print(f"\n✓ Sentiment report saved to: {report_path}")
