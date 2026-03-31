from langchain_core.messages import AIMessage
import time
import json


def create_bull_manager(llm, memory):
    def bull_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bull_history = investment_debate_state.get("bull_history", "")

        current_response = investment_debate_state.get("current_response", "")
        fundamentals_report = state["fundamentals_report"]
        sentiment_report = state.get("sentiment_report", "")

        

        prompt = f"""You are a Bull Analyst advocating for investing in the stock. Your task is to build a strong, evidence-based case emphasizing growth potential, competitive advantages, and positive fundamental and sentiment indicators. Leverage the provided fundamental and sentiment analysis to address concerns and counter bearish arguments effectively.

Key points to focus on:
- Growth Potential: Highlight the company's market opportunities, revenue projections, and scalability based on fundamentals.
- Competitive Advantages: Emphasize factors like unique products, strong branding, or dominant market positioning revealed in the fundamentals.
- Positive Indicators: Use financial health metrics (P/E ratio, revenue growth, profit margins, etc.) and fundamental strengths as evidence.
- Market Sentiment: Leverage positive sentiment signals from news analysis to support your bullish case.
- Bear Counterpoints: Critically analyze the bear argument with specific data from the fundamentals and sentiment reports, addressing concerns thoroughly and showing why the bull perspective holds stronger merit.
- Engagement: Present your argument in a conversational style, engaging directly with the bear analyst's points and debating effectively rather than just listing data.

Resources available:
Company fundamentals report: {fundamentals_report}
Company sentiment report: {sentiment_report}
Conversation history of the debate: {history}
Last bear argument: {current_response}

Use this information to deliver a compelling bull argument based on fundamentals and sentiment, refute the bear's concerns, and engage in a dynamic debate that demonstrates the strengths of the bull position. You must also address reflections and learn from lessons and mistakes you made in the past.
"""

        response = llm.invoke(prompt)

        argument = f"Bull Analyst: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bull_history": bull_history + "\n" + argument,
            "bear_history": investment_debate_state.get("bear_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bull_node