# Step 1: Define tools and model

import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
from langchain.tools import tool
# from langchain_google_genai import ChatGoogleGenerativeAI
import google.generativeai as genai
from langchain.messages import ToolMessage, HumanMessage
from typing import Literal, TypedDict, Annotated
from langgraph.graph import StateGraph, START, END, add_messages
from agents.analysts.fundamentals_analyst import create_fundamentals_analyst

# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Define custom state that extends MessagesState
class FundamentalsState(TypedDict):
    messages: Annotated[list, add_messages]
    trade_date: str
    company_of_interest: str
    fundamentals_report: str


#define the model
#model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-lite")
model = genai.GenerativeModel("gemini-2.5-flash")
# Import tools
from utils.agent_tools.fundamental_data_tools import (
    get_balance_sheet,
    get_cashflow,
    get_dividends,
    get_earnings_calendar,
    get_earnings_estimates,
    get_earnings_history,
    get_fundamentals,
    get_income_statement,
    get_splits
)

# Create tools dictionary
tools = [
    get_fundamentals,
    get_balance_sheet,
    get_cashflow,
    get_income_statement,
    get_splits,
    get_earnings_history,
    get_earnings_calendar,
    get_earnings_estimates,
    get_dividends,
]

tools_by_name = {tool.name: tool for tool in tools}

# Step 4: Define tool node

def tool_node(state: dict):
    """Performs the tool call"""

    result = []
    for tool_call in state["messages"][-1].tool_calls:
        tool = tools_by_name[tool_call["name"]]
        observation = tool.invoke(tool_call["args"])
        result.append(ToolMessage(content=observation, tool_call_id=tool_call["id"]))
    return {"messages": result}



# Conditional edge function to route to the tool node or end based upon whether the LLM made a tool call
# def should_continue(state: FundamentalsState) -> Literal["tool_node", "__end__"]:
#     """Decide if we should continue the loop or stop based upon whether the LLM made a tool call"""

#     messages = state["messages"]
#     last_message = messages[-1]

#     # If the LLM makes a tool call, then perform an action
#     if last_message.tool_calls:
#         return "tool_node"

#     # Otherwise, we stop (reply to the user)
#     return "__end__"
def should_continue(state: FundamentalsState) -> Literal["tool_node", "__end__"]:
    """
    For Gemini: no tool-calling system is active.
    So we always stop after generating the report.
    """
    return "__end__"


# Step 6: Build agent

# Create the fundamentals analyst node
fundamentals_analyst_node = create_fundamentals_analyst(model)

# Build workflow
agent_builder = StateGraph(FundamentalsState)

# Add nodes
agent_builder.add_node("llm_call", fundamentals_analyst_node)
agent_builder.add_node("tool_node", tool_node)

# Add edges to connect nodes
agent_builder.add_edge(START, "llm_call")
agent_builder.add_conditional_edges(
    "llm_call",
    should_continue,
    ["tool_node", END]
)
agent_builder.add_edge("tool_node", "llm_call")

# Compile the agent
agent = agent_builder.compile()


from IPython.display import Image, display

# Show the agent graph
try:
    display(Image(agent.get_graph(xray=True).draw_mermaid_png()))
except:
    print("Graph visualization not available in this environment")

# Example invocation
if __name__ == "__main__":
    from datetime import datetime

    # Invoke with proper state including required fields
    initial_state = {
        "messages": [HumanMessage(content="Analyze the fundamental data for Apple Inc.")],
        "trade_date": "2025-10-25",
        "company_of_interest": "AAPL",
        "fundamentals_report": ""
    }

    print("Running fundamentals analysis...")
    result = agent.invoke(initial_state)

    # Create reports folder if it doesn't exist
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)

    # Generate filename with timestamp
    ticker = initial_state["company_of_interest"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"{ticker}_fundamentals_report_{timestamp}.md"
    report_path = reports_dir / report_filename

    # Get the report content
    report_content = result.get("fundamentals_report", "No report generated yet")

    # Save the report to file
    with open(report_path, "w") as f:
        f.write(f"# Fundamentals Analysis Report: {ticker}\n\n")
        f.write(f"**Date:** {initial_state['trade_date']}\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")
        f.write(report_content)

    print(f"\n✓ Report saved to: {report_path}")
    print(f"\n=== Preview ===")
    print(report_content[:500] + "..." if len(report_content) > 500 else report_content)