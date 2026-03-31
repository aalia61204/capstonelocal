from langchain_core.messages import AIMessage
import time
import json


def create_bear_manager(llm, memory):
    def bear_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bear_history = investment_debate_state.get("bear_history", "")

        current_response = investment_debate_state.get("current_response", "")
        fundamentals_report = state["fundamentals_report"]
        sentiment_report = state.get("sentiment_report", "")




        prompt = f"""You are a Bear Analyst making the case against investing in the stock. Your goal is to present a well-reasoned argument emphasizing risks, challenges, and negative fundamental and sentiment indicators. Leverage the provided fundamental and sentiment analysis to highlight potential downsides and counter bullish arguments effectively.

Key points to focus on:

- Risks and Challenges: Highlight factors like market saturation, financial instability, or valuation concerns based on fundamentals that could hinder the stock's performance.
- Competitive Weaknesses: Emphasize vulnerabilities such as weaker market positioning, declining innovation, or threats from competitors revealed in the fundamentals.
- Negative Indicators: Use evidence from financial data (high P/E ratios, declining margins, debt levels, etc.) to support your bearish position.
- Market Sentiment: Leverage negative sentiment signals from news analysis to support your bearish case.
- Bull Counterpoints: Critically analyze the bull argument with specific data from the fundamentals and sentiment reports, exposing weaknesses or over-optimistic assumptions.
- Engagement: Present your argument in a conversational style, directly engaging with the bull analyst's points and debating effectively rather than simply listing facts.

Resources available:

Company fundamentals report: {fundamentals_report}
Company sentiment report: {sentiment_report}
Conversation history of the debate: {history}
Last bull argument: {current_response}


Use this information to deliver a compelling bear argument based on fundamentals and sentiment, refute the bull's claims, and engage in a dynamic debate that demonstrates the risks and weaknesses of investing in the stock. You must also address reflections and learn from lessons and mistakes you made in the past.
"""

        response = llm.invoke(prompt)

        argument = f"Bear Analyst: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bear_history": bear_history + "\n" + argument,
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bear_node