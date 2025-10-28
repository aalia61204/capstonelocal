
# from utils.agent_tools.fundamental_data_tools import get_balance_sheet, get_cashflow, get_dividends,get_earnings_calendar,get_earnings_estimates,get_earnings_history,get_fundamentals,get_income_statement,get_splits
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# def create_fundamentals_analyst(llm):
#     def fundamentals_analyst_node(state):
#         current_date = state["trade_date"]
#         ticker = state["company_of_interest"]
#         company_name = state["company_of_interest"]

#         tools = [
#             get_fundamentals,
#             get_balance_sheet,
#             get_cashflow,
#             get_income_statement,
#             get_splits,
#             get_earnings_history,
#             get_earnings_calendar,
#             get_earnings_estimates,
#             get_dividends,

#         ]

#         system_message = (
#             "You are a researcher tasked with analyzing fundamental information over the past week about a company. Please write a comprehensive report of the company's fundamental information such as financial documents, company profile, basic company financials, and company financial history to gain a full view of the company's fundamental information to inform traders. Make sure to include as much detail as possible. Do not simply state the trends are mixed, provide detailed and finegrained analysis and insights that may help traders make decisions."
#             + " Make sure to append a Markdown table at the end of the report to organize key points in the report, organized and easy to read."
#             + " Use the available tools to analyze fundamental data: "
#             +  "1. `get_fundamentals` - Retrieve comprehensive company overview including sector, industry, market cap, PE ratio, dividend yield, and key financial metrics. "
#             +  "2. `get_balance_sheet` - Access balance sheet data showing assets, liabilities, and shareholders' equity (quarterly or annual). "
#             +  "3. `get_cashflow` - Analyze cash flow statements including operating, investing, and financing activities (quarterly or annual). "
#             +  "4. `get_income_statement` - Examine income statements with revenue, expenses, and profitability metrics (quarterly or annual). "
#             +  "5. `get_earnings_history` - Review historical earnings per share (EPS) data including analyst estimates and surprise metrics. "
#             +  "6. `get_earnings_calendar` - Check upcoming earnings announcements expected in the next 3-12 months. "
#             +  "7. `get_earnings_estimates` - Access analyst EPS and revenue estimates with analyst count and revision history. "
#             +  "8. `get_dividends` - Retrieve dividend payment history and upcoming dividend information. "
#             +  "9. `get_splits` - View historical stock split events and their details.",
#         )

#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 (
#                     "system",
#                     "You are a helpful AI assistant, collaborating with other assistants."
#                     " Use the provided tools to progress towards answering the question."
#                     " If you are unable to fully answer, that's OK; another assistant with different tools"
#                     " will help where you left off. Execute what you can to make progress."
#                     " If you or any other assistant has the FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** or deliverable,"
#                     " prefix your response with FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** so the team knows to stop."
#                     " You have access to the following tools: {tool_names}.\n{system_message}"
#                     "For your reference, the current date is {current_date}. The company we want to look at is {ticker}",
#                 ),
#                 MessagesPlaceholder(variable_name="messages"),
#             ]
#         )

#         prompt = prompt.partial(system_message=system_message)
#         prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
#         prompt = prompt.partial(current_date=current_date)
#         prompt = prompt.partial(ticker=ticker)

#         chain = prompt | llm.bind_tools(tools)

#         result = chain.invoke(state["messages"])

#         report = ""

#         if len(result.tool_calls) == 0:
#             report = result.content

#         return {
#             "messages": [result],
#             "fundamentals_report": report,
#         }

#     return fundamentals_analyst_node
from utils.agent_tools.fundamental_data_tools import (
    get_balance_sheet,
    get_cashflow,
    get_dividends,
    get_earnings_calendar,
    get_earnings_estimates,
    get_earnings_history,
    get_fundamentals,
    get_income_statement,
    get_splits,
)
import google.generativeai as genai
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

def create_fundamentals_analyst(llm):
    def fundamentals_analyst_node(state):
        current_date = state["trade_date"]
        ticker = state["company_of_interest"]
        company_name = state["company_of_interest"]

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

        # Build the system prompt text
        prompt_text = f"""
        You are a financial research analyst tasked with analyzing the *fundamental information* 
        about a company ({company_name}) as of {current_date}.

        Please write a comprehensive, detailed report covering:
        - Financial statements (income statement, balance sheet, cash flow)
        - Company profile and historical performance
        - Key ratios (P/E, P/B, dividend yield, etc.)
        - Analyst estimates, earnings trends, and dividends
        - Stock splits or recent financial events

        Use insights from the following data sources (tools): 
        {", ".join([t.name for t in tools])}.

        **Important:**  
        - Be quantitative, specific, and avoid vague terms like "mixed trends".
        - Highlight growth patterns, risks, and valuation insights.
        - End with a Markdown table summarizing all key metrics and interpretations.
        """

        # Run the Gemini model
        result = llm.generate_content(prompt_text)

        # Extract the text from Gemini response
        report = result.text if result and hasattr(result, "text") else ""

        return {
            "messages": [prompt_text, report],
            "fundamentals_report": report,
        }

    return fundamentals_analyst_node
