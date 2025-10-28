import google.generativeai as genai
from dotenv import load_dotenv
import os
from utils.agent_tools.sentiment_data_tools import get_recent_news

# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

def create_sentiment_analyst(llm):
    def sentiment_analyst_node(state):
        company = state["company_of_interest"]
        current_date = state["trade_date"]

        # 1️) Fetch recent company news
        news_data = get_recent_news(company, days=7)

        # 2️) Build prompt
        prompt_text = f"""
        You are a financial sentiment analyst.
        Analyze recent financial news for {company} up to {current_date}.
        Here is the news data (each item includes headline, date, and snippet):

        {news_data}

        Please:
        - Classify each headline as Positive, Negative, or Neutral.
        - Consider how recent the article is (more recent = more important).
        - Identify key drivers of sentiment (earnings, innovation, layoffs, lawsuits, etc.).
        - Compute an overall sentiment index (-1 to +1) and provide justification.
        - Write a summary paragraph + Markdown table of headlines, sentiment, and reasoning.
        """

        # 3️) Run Gemini
        result = llm.generate_content(prompt_text)
        report = result.text if result and hasattr(result, "text") else ""

        return {
            "messages": [prompt_text, report],
            "sentiment_report": report,
        }

    return sentiment_analyst_node
