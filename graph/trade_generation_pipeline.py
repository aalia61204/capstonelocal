# # """
# # Trade Generation Pipeline
# # Runs fundamentals analyst + live sentiment analyst + bull/bear managers
# # to generate investment recommendations and save a machine-readable markdown report.
# # """

# # import os
# # import re
# # import sys
# # from pathlib import Path
# # from datetime import datetime
# # from typing import Literal, TypedDict, Annotated

# # import pandas as pd
# # from dotenv import load_dotenv
# # from langchain_openai import ChatOpenAI
# # from langchain.messages import HumanMessage, AIMessage
# # from langgraph.graph import StateGraph, START, END, add_messages

# # # Add project root to Python path
# # project_root = Path(__file__).parent.parent
# # sys.path.insert(0, str(project_root))

# # # Import analyst and manager node creators
# # from agents.analysts.fundamentals_analyst import create_fundamentals_analyst
# # from agents.analysts.sentiment_analyst import create_sentiment_analyst
# # from agents.managers.bull_manager import create_bull_manager
# # from agents.managers.bear_manager import create_bear_manager

# # # Load environment variables
# # load_dotenv()


# # # ==========================
# # # STATE DEFINITIONS
# # # ==========================

# # class InvestmentDebateState(TypedDict):
# #     history: str
# #     bull_history: str
# #     bear_history: str
# #     current_response: str
# #     count: int


# # class TradeGenerationState(TypedDict):
# #     messages: Annotated[list, add_messages]
# #     trade_date: str
# #     company_of_interest: str

# #     fundamentals_report: str
# #     sentiment_report: str
# #     sentiment_score: float
# #     csv_path: str

# #     investment_debate_state: InvestmentDebateState
# #     final_recommendation: str


# # # ==========================
# # # SIMPLE MEMORY SYSTEM
# # # ==========================

# # class SimpleMemory:
# #     def __init__(self):
# #         self.memories = []

# #     def add_memory(self, situation: str, recommendation: str):
# #         self.memories.append(
# #             {
# #                 "situation": situation,
# #                 "recommendation": recommendation,
# #                 "timestamp": datetime.now().isoformat(),
# #             }
# #         )

# #     def get_memories(self, current_situation: str, n_matches: int = 2):
# #         return self.memories[-n_matches:] if self.memories else []


# # # ==========================
# # # MODEL ADAPTER
# # # ==========================

# # class UnifiedLLM:
# #     """
# #     Adapter so the same model can be used by:
# #     - LangChain-style nodes expecting .invoke(...)
# #     - sentiment_analyst expecting .generate_content(...).text
# #     """

# #     def __init__(self, model_name: str, api_key: str, api_base: str):
# #         self.client = ChatOpenAI(
# #             model=model_name,
# #             openai_api_key=api_key,
# #             openai_api_base=api_base,
# #         )

# #     def invoke(self, prompt):
# #         return self.client.invoke(prompt)

# #     def generate_content(self, prompt: str):
# #         resp = self.client.invoke(prompt)

# #         class Response:
# #             def __init__(self, text: str):
# #                 self.text = text

# #         text = resp.content if hasattr(resp, "content") else str(resp)
# #         return Response(text)


# # # ==========================
# # # RECOMMENDATION EXTRACTOR
# # # ==========================

# # def extract_final_trade_recommendation(final_text: str) -> str:
# #     """
# #     Extract BUY / HOLD / SELL from executor output.
# #     Falls back to UNKNOWN if not found.
# #     """
# #     if not final_text:
# #         return "UNKNOWN"

# #     patterns = [
# #         r"###\s*Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
# #         r"Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
# #         r"Final Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
# #     ]

# #     for pattern in patterns:
# #         m = re.search(pattern, final_text, flags=re.IGNORECASE)
# #         if m:
# #             return m.group(1).upper()

# #     return "UNKNOWN"


# # # ==========================
# # # EXECUTOR NODE
# # # ==========================

# # def create_executor(llm):

# #     def executor_node(state: TradeGenerationState):
# #         full_history = state["investment_debate_state"].get("history", "")

# #         prompt = f"""
# # You are the EXECUTOR - a senior investment advisor tasked with weighing arguments
# # and making the final investment decision.

# # ## Fundamental Analysis Report:
# # {state.get('fundamentals_report', 'Not available')}

# # ## Sentiment Analysis Report:
# # {state.get('sentiment_report', 'Not available')}

# # ## Sentiment Score:
# # {state.get('sentiment_score', 0.0)}

# # ## Bull vs Bear Debate:
# # {full_history}

# # Provide your final recommendation using this exact structure:

# # ### Final Investment Recommendation: [BUY/HOLD/SELL]

# # Conviction Level: [High/Medium/Low]

# # Argument Analysis:
# # - Bull's Strongest Points
# # - Bear's Strongest Points
# # - Weighing Decision

# # Key Supporting Points:
# # - Point 1
# # - Point 2
# # - Point 3

# # Key Risks:
# # - Risk 1
# # - Risk 2

# # Position Sizing Suggestion:
# # [% of portfolio]
# # """

# #         response = llm.invoke(prompt)

# #         return {
# #             "final_recommendation": response.content,
# #             "messages": [AIMessage(content=response.content)],
# #         }

# #     return executor_node


# # # ==========================
# # # DEBATE ROUTING LOGIC
# # # ==========================

# # def should_continue_debate(
# #     state: TradeGenerationState,
# # ) -> Literal["bull_manager", "bear_manager", "executor"]:
# #     debate_state = state["investment_debate_state"]
# #     count = debate_state.get("count", 0)

# #     MAX_ROUNDS = 6

# #     if count >= MAX_ROUNDS:
# #         return "executor"

# #     if count % 2 == 0:
# #         return "bull_manager"
# #     return "bear_manager"


# # # ==========================
# # # BUILD GRAPH
# # # ==========================

# # def build_trade_generation_graph():
# #     openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
# #     if not openrouter_api_key:
# #         raise ValueError("⚠️ No OPENROUTER_API_KEY found in .env!")

# #     model = UnifiedLLM(
# #         model_name="openai/gpt-4o-mini",
# #         api_key=openrouter_api_key,
# #         api_base="https://openrouter.ai/api/v1",
# #     )

# #     memory = SimpleMemory()

# #     fundamentals_analyst = create_fundamentals_analyst(model)
# #     sentiment_analyst = create_sentiment_analyst(model)
# #     bull_manager = create_bull_manager(model, memory)
# #     bear_manager = create_bear_manager(model, memory)
# #     executor = create_executor(model)

# #     workflow = StateGraph(TradeGenerationState)

# #     workflow.add_node("fundamentals_analyst", fundamentals_analyst)
# #     workflow.add_node("sentiment_analyst", sentiment_analyst)
# #     workflow.add_node("bull_manager", bull_manager)
# #     workflow.add_node("bear_manager", bear_manager)
# #     workflow.add_node("executor", executor)

# #     # Phase 1: fundamentals + sentiment
# #     workflow.add_edge(START, "fundamentals_analyst")
# #     workflow.add_edge(START, "sentiment_analyst")

# #     # Phase 2: both must complete before debate
# #     workflow.add_edge("fundamentals_analyst", "bull_manager")
# #     workflow.add_edge("sentiment_analyst", "bull_manager")

# #     # Debate loop
# #     workflow.add_conditional_edges(
# #         "bull_manager",
# #         should_continue_debate,
# #         {
# #             "bull_manager": "bull_manager",
# #             "bear_manager": "bear_manager",
# #             "executor": "executor",
# #         },
# #     )

# #     workflow.add_conditional_edges(
# #         "bear_manager",
# #         should_continue_debate,
# #         {
# #             "bull_manager": "bull_manager",
# #             "bear_manager": "bear_manager",
# #             "executor": "executor",
# #         },
# #     )

# #     workflow.add_edge("executor", END)

# #     return workflow.compile(), memory


# # # ==========================
# # # MAIN EXECUTION
# # # ==========================

# # if __name__ == "__main__":
# #     print("Building trade generation pipeline...")
# #     agent, memory = build_trade_generation_graph()

# #     ticker = "NVDA"
# #     start_date = "2023-05-25"
# #     end_date = "2023-05-30"
# #     trade_dates = pd.date_range(start=start_date, end=end_date, freq="B")

# #     reports_dir = project_root / "reports"
# #     reports_dir.mkdir(exist_ok=True)

# #     print(f"\nGenerating reports for {ticker} from {start_date} to {end_date}...")

# #     for dt in trade_dates:
# #         trade_date = dt.strftime("%Y-%m-%d")

# #         initial_state: TradeGenerationState = {
# #             "messages": [
# #                 HumanMessage(
# #                     content=f"Analyze {ticker} and provide investment recommendation"
# #                 )
# #             ],
# #             "trade_date": trade_date,
# #             "company_of_interest": ticker,
# #             "fundamentals_report": "",
# #             "sentiment_report": "",
# #             "sentiment_score": 0.0,
# #             "csv_path": "",
# #             "investment_debate_state": {
# #                 "history": "",
# #                 "bull_history": "",
# #                 "bear_history": "",
# #                 "current_response": "",
# #                 "count": 0,
# #             },
# #             "final_recommendation": "",
# #         }

# #         print(f"\nRunning trade generation pipeline for {ticker} on {trade_date}...")

# #         try:
# #             result = agent.invoke(initial_state)

# #             final_trade_recommendation = extract_final_trade_recommendation(
# #                 result.get("final_recommendation", "")
# #             )

# #             sentiment_score = result.get("sentiment_score", 0.0)
# #             csv_path = result.get("csv_path", "")

# #             timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
# #             report_filename = (
# #                 f"{ticker}_trade_recommendation_{trade_date}_{timestamp}.md"
# #             )
# #             report_path = reports_dir / report_filename

# #             report_content = f"""# Trade Generation Report: {ticker}

# # Ticker: {ticker}
# # Date: {trade_date}
# # Final Trade Recommendation: {final_trade_recommendation}

# # **Trade Date:** {trade_date}
# # **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# # **Sentiment Score:** {sentiment_score}
# # **Sentiment CSV:** {csv_path if csv_path else 'Not available'}

# # ---

# # ## Fundamentals Analysis
# # {result.get('fundamentals_report', 'Not available')}

# # ---

# # ## Sentiment Analysis
# # {result.get('sentiment_report', 'Not available')}

# # ---

# # ## Investment Debate
# # {result.get('investment_debate_state', {}).get('history', 'No debate history')}

# # ---

# # ## Final Recommendation
# # {result.get('final_recommendation', 'No recommendation generated')}
# # """

# #             with open(report_path, "w", encoding="utf-8") as f:
# #                 f.write(report_content)

# #             print(f"✓ Report saved to: {report_path}")
# #             print(f"✓ Extracted Final Trade Recommendation: {final_trade_recommendation}")
# #             print(f"✓ Sentiment Score: {sentiment_score}")
# #             if csv_path:
# #                 print(f"✓ Sentiment CSV: {csv_path}")

# #         except Exception as e:
# #             print(f"✗ Failed for {trade_date}: {e}")

# """
# Trade Generation Pipeline
# Runs fundamentals analyst + live sentiment analyst + bull/bear managers
# to generate investment recommendations and save a machine-readable markdown report.
# """

# import os
# import re
# import sys
# from pathlib import Path
# from datetime import datetime
# from typing import Literal, TypedDict, Annotated

# import pandas as pd
# from dotenv import load_dotenv
# from langchain_openai import ChatOpenAI
# from langchain.messages import HumanMessage, AIMessage
# from langgraph.graph import StateGraph, START, END, add_messages

# # Add project root to Python path
# project_root = Path(__file__).parent.parent
# sys.path.insert(0, str(project_root))

# # Import analyst and manager node creators
# from agents.analysts.fundamentals_analyst import create_fundamentals_analyst
# from agents.analysts.sentiment_analyst import create_sentiment_analyst
# from agents.managers.bull_manager import create_bull_manager
# from agents.managers.bear_manager import create_bear_manager

# # Load environment variables
# load_dotenv()


# # ==========================
# # STATE DEFINITIONS
# # ==========================

# class InvestmentDebateState(TypedDict):
#     history: str
#     bull_history: str
#     bear_history: str
#     current_response: str
#     count: int


# class TradeGenerationState(TypedDict):
#     messages: Annotated[list, add_messages]
#     trade_date: str
#     start_date: str
#     end_date: str
#     company_of_interest: str

#     fundamentals_report: str
#     sentiment_report: str
#     sentiment_score: float
#     csv_path: str

#     investment_debate_state: InvestmentDebateState
#     final_recommendation: str


# # ==========================
# # SIMPLE MEMORY SYSTEM
# # ==========================

# class SimpleMemory:
#     def __init__(self):
#         self.memories = []

#     def add_memory(self, situation: str, recommendation: str):
#         self.memories.append(
#             {
#                 "situation": situation,
#                 "recommendation": recommendation,
#                 "timestamp": datetime.now().isoformat(),
#             }
#         )

#     def get_memories(self, current_situation: str, n_matches: int = 2):
#         return self.memories[-n_matches:] if self.memories else []


# # ==========================
# # MODEL ADAPTER
# # ==========================

# class UnifiedLLM:
#     """
#     Adapter so the same model can be used by:
#     - LangChain-style nodes expecting .invoke(...)
#     - sentiment_analyst expecting .generate_content(...).text
#     """

#     def __init__(self, model_name: str, api_key: str, api_base: str):
#         self.client = ChatOpenAI(
#             model=model_name,
#             openai_api_key=api_key,
#             openai_api_base=api_base,
#         )

#     def invoke(self, prompt):
#         return self.client.invoke(prompt)

#     def generate_content(self, prompt: str):
#         resp = self.client.invoke(prompt)

#         class Response:
#             def __init__(self, text: str):
#                 self.text = text

#         text = resp.content if hasattr(resp, "content") else str(resp)
#         return Response(text)


# # ==========================
# # RECOMMENDATION EXTRACTOR
# # ==========================

# def extract_final_trade_recommendation(final_text: str) -> str:
#     """
#     Extract BUY / HOLD / SELL from executor output.
#     Falls back to UNKNOWN if not found.
#     """
#     if not final_text:
#         return "UNKNOWN"

#     patterns = [
#         r"###\s*Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
#         r"Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
#         r"Final Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
#     ]

#     for pattern in patterns:
#         m = re.search(pattern, final_text, flags=re.IGNORECASE)
#         if m:
#             return m.group(1).upper()

#     return "UNKNOWN"


# # ==========================
# # EXECUTOR NODE
# # ==========================

# def create_executor(llm):

#     def executor_node(state: TradeGenerationState):
#         full_history = state["investment_debate_state"].get("history", "")

#         prompt = f"""
# You are the EXECUTOR - a senior investment advisor tasked with weighing arguments
# and making the final investment decision.

# ## Company:
# {state.get('company_of_interest', 'Unknown')}

# ## Analysis Window:
# {state.get('start_date', 'Unknown')} to {state.get('end_date', 'Unknown')}

# ## Fundamental Analysis Report:
# {state.get('fundamentals_report', 'Not available')}

# ## Sentiment Analysis Report:
# {state.get('sentiment_report', 'Not available')}

# ## Sentiment Score:
# {state.get('sentiment_score', 0.0)}

# ## Bull vs Bear Debate:
# {full_history}

# Provide your final recommendation using this exact structure:

# ### Final Investment Recommendation: [BUY/HOLD/SELL]

# Conviction Level: [High/Medium/Low]

# Argument Analysis:
# - Bull's Strongest Points
# - Bear's Strongest Points
# - Weighing Decision

# Key Supporting Points:
# - Point 1
# - Point 2
# - Point 3

# Key Risks:
# - Risk 1
# - Risk 2

# Position Sizing Suggestion:
# [% of portfolio]
# """

#         response = llm.invoke(prompt)

#         return {
#             "final_recommendation": response.content,
#             "messages": [AIMessage(content=response.content)],
#         }

#     return executor_node


# # ==========================
# # DEBATE ROUTING LOGIC
# # ==========================

# def should_continue_debate(
#     state: TradeGenerationState,
# ) -> Literal["bull_manager", "bear_manager", "executor"]:
#     debate_state = state["investment_debate_state"]
#     count = debate_state.get("count", 0)

#     MAX_ROUNDS = 6

#     if count >= MAX_ROUNDS:
#         return "executor"

#     if count % 2 == 0:
#         return "bull_manager"
#     return "bear_manager"


# # ==========================
# # BUILD GRAPH
# # ==========================

# def build_trade_generation_graph():
#     openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
#     if not openrouter_api_key:
#         raise ValueError("⚠️ No OPENROUTER_API_KEY found in .env!")

#     model = UnifiedLLM(
#         model_name="openai/gpt-4o-mini",
#         api_key=openrouter_api_key,
#         api_base="https://openrouter.ai/api/v1",
#     )

#     memory = SimpleMemory()

#     fundamentals_analyst = create_fundamentals_analyst(model)
#     sentiment_analyst = create_sentiment_analyst(model)
#     bull_manager = create_bull_manager(model, memory)
#     bear_manager = create_bear_manager(model, memory)
#     executor = create_executor(model)

#     workflow = StateGraph(TradeGenerationState)

#     workflow.add_node("fundamentals_analyst", fundamentals_analyst)
#     workflow.add_node("sentiment_analyst", sentiment_analyst)
#     workflow.add_node("bull_manager", bull_manager)
#     workflow.add_node("bear_manager", bear_manager)
#     workflow.add_node("executor", executor)

#     # Phase 1: fundamentals + sentiment
#     workflow.add_edge(START, "fundamentals_analyst")
#     workflow.add_edge(START, "sentiment_analyst")

#     # Phase 2: both must complete before debate
#     workflow.add_edge("fundamentals_analyst", "bull_manager")
#     workflow.add_edge("sentiment_analyst", "bull_manager")

#     # Debate loop
#     workflow.add_conditional_edges(
#         "bull_manager",
#         should_continue_debate,
#         {
#             "bull_manager": "bull_manager",
#             "bear_manager": "bear_manager",
#             "executor": "executor",
#         },
#     )

#     workflow.add_conditional_edges(
#         "bear_manager",
#         should_continue_debate,
#         {
#             "bull_manager": "bull_manager",
#             "bear_manager": "bear_manager",
#             "executor": "executor",
#         },
#     )

#     workflow.add_edge("executor", END)

#     return workflow.compile(), memory


# # ==========================
# # DATE HELPERS
# # ==========================

# def get_monthly_trade_dates(months: int = 12) -> pd.DatetimeIndex:
#     """
#     Returns month-end dates for the last `months` months, including the current month.
#     """
#     today = pd.Timestamp.today().normalize()
#     start = (today - pd.DateOffset(months=months - 1)).replace(day=1)
#     return pd.date_range(start=start, end=today, freq="M")


# def get_month_window(dt: pd.Timestamp) -> tuple[str, str]:
#     """
#     Given a month-end-ish date, return the first and last day of that month.
#     """
#     month_start = dt.replace(day=1)
#     month_end = dt
#     return month_start.strftime("%Y-%m-%d"), month_end.strftime("%Y-%m-%d")


# # ==========================
# # MAIN EXECUTION
# # ==========================

# if __name__ == "__main__":
#     print("Building trade generation pipeline...")
#     agent, memory = build_trade_generation_graph()

#     ticker = "NVDA"
#     trade_dates = get_monthly_trade_dates(months=12)

#     reports_dir = project_root / "reports"
#     reports_dir.mkdir(exist_ok=True)

#     overall_start = trade_dates.min().strftime("%Y-%m-%d")
#     overall_end = trade_dates.max().strftime("%Y-%m-%d")

#     print(f"\nGenerating monthly reports for {ticker} from {overall_start} to {overall_end}...")

#     for dt in trade_dates:
#         trade_date = dt.strftime("%Y-%m-%d")
#         start_date, end_date = get_month_window(dt)
#         month_label = dt.strftime("%Y-%m")

#         initial_state: TradeGenerationState = {
#             "messages": [
#                 HumanMessage(
#                     content=(
#                         f"Analyze {ticker} and provide an investment recommendation "
#                         f"for the period {start_date} to {end_date}."
#                     )
#                 )
#             ],
#             "trade_date": trade_date,
#             "start_date": start_date,
#             "end_date": end_date,
#             "company_of_interest": ticker,
#             "fundamentals_report": "",
#             "sentiment_report": "",
#             "sentiment_score": 0.0,
#             "csv_path": "",
#             "investment_debate_state": {
#                 "history": "",
#                 "bull_history": "",
#                 "bear_history": "",
#                 "current_response": "",
#                 "count": 0,
#             },
#             "final_recommendation": "",
#         }

#         print(
#             f"\nRunning trade generation pipeline for {ticker} | "
#             f"month={month_label} | window={start_date} to {end_date}..."
#         )

#         try:
#             result = agent.invoke(initial_state)

#             final_trade_recommendation = extract_final_trade_recommendation(
#                 result.get("final_recommendation", "")
#             )

#             sentiment_score = result.get("sentiment_score", 0.0)
#             csv_path = result.get("csv_path", "")

#             timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#             report_filename = (
#                 f"{ticker}_monthly_trade_recommendation_{month_label}_{timestamp}.md"
#             )
#             report_path = reports_dir / report_filename

#             report_content = f"""# Trade Generation Report: {ticker}

# Ticker: {ticker}
# Month: {month_label}
# Trade Date: {trade_date}
# Analysis Window: {start_date} to {end_date}
# Final Trade Recommendation: {final_trade_recommendation}

# **Ticker:** {ticker}
# **Month:** {month_label}
# **Trade Date:** {trade_date}
# **Analysis Start Date:** {start_date}
# **Analysis End Date:** {end_date}
# **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# **Sentiment Score:** {sentiment_score}
# **Sentiment CSV:** {csv_path if csv_path else 'Not available'}

# ---

# ## Fundamentals Analysis
# {result.get('fundamentals_report', 'Not available')}

# ---

# ## Sentiment Analysis
# {result.get('sentiment_report', 'Not available')}

# ---

# ## Investment Debate
# {result.get('investment_debate_state', {}).get('history', 'No debate history')}

# ---

# ## Final Recommendation
# {result.get('final_recommendation', 'No recommendation generated')}
# """

#             with open(report_path, "w", encoding="utf-8") as f:
#                 f.write(report_content)

#             print(f"✓ Report saved to: {report_path}")
#             print(f"✓ Extracted Final Trade Recommendation: {final_trade_recommendation}")
#             print(f"✓ Sentiment Score: {sentiment_score}")
#             if csv_path:
#                 print(f"✓ Sentiment CSV: {csv_path}")

#         except Exception as e:
#             print(f"✗ Failed for {month_label}: {e}")
"""
Trade Generation Pipeline
Runs fundamentals analyst + live sentiment analyst + bull/bear managers
to generate investment recommendations and save a machine-readable markdown report.
"""

import os
import re
import sys
from pathlib import Path
from datetime import datetime
from typing import Literal, TypedDict, Annotated

import pandas as pd
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END, add_messages

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import analyst and manager node creators
from agents.analysts.fundamentals_analyst import create_fundamentals_analyst
from agents.analysts.sentiment_analyst import create_sentiment_analyst
from agents.managers.bull_manager import create_bull_manager
from agents.managers.bear_manager import create_bear_manager

# Load environment variables
load_dotenv()


# ==========================
# STATE DEFINITIONS
# ==========================

class InvestmentDebateState(TypedDict):
    history: str
    bull_history: str
    bear_history: str
    current_response: str
    count: int


class TradeGenerationState(TypedDict):
    messages: Annotated[list, add_messages]
    trade_date: str
    start_date: str
    end_date: str
    company_of_interest: str

    fundamentals_report: str
    sentiment_report: str
    sentiment_score: float
    sentiment_signal: str
    csv_path: str

    investment_debate_state: InvestmentDebateState
    final_recommendation: str


# ==========================
# SIMPLE MEMORY SYSTEM
# ==========================

class SimpleMemory:
    def __init__(self):
        self.memories = []

    def add_memory(self, situation: str, recommendation: str):
        self.memories.append(
            {
                "situation": situation,
                "recommendation": recommendation,
                "timestamp": datetime.now().isoformat(),
            }
        )

    def get_memories(self, current_situation: str, n_matches: int = 2):
        return self.memories[-n_matches:] if self.memories else []


# ==========================
# MODEL ADAPTER
# ==========================

class UnifiedLLM:
    """
    Adapter so the same model can be used by:
    - LangChain-style nodes expecting .invoke(...)
    - sentiment_analyst expecting .generate_content(...).text
    """

    def __init__(self, model_name: str, api_key: str, api_base: str):
        self.client = ChatOpenAI(
            model=model_name,
            openai_api_key=api_key,
            openai_api_base=api_base,
        )

    def invoke(self, prompt):
        return self.client.invoke(prompt)

    def generate_content(self, prompt: str):
        resp = self.client.invoke(prompt)

        class Response:
            def __init__(self, text: str):
                self.text = text

        text = resp.content if hasattr(resp, "content") else str(resp)
        return Response(text)


# ==========================
# RECOMMENDATION EXTRACTOR
# ==========================

def extract_final_trade_recommendation(final_text: str) -> str:
    """
    Extract BUY / HOLD / SELL from executor output.
    Falls back to UNKNOWN if not found.
    """
    if not final_text:
        return "UNKNOWN"

    patterns = [
        r"###\s*Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
        r"Final Investment Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
        r"Final Recommendation\s*:\s*\[?\s*(BUY|HOLD|SELL)\s*\]?",
    ]

    for pattern in patterns:
        m = re.search(pattern, final_text, flags=re.IGNORECASE)
        if m:
            return m.group(1).upper()

    return "UNKNOWN"


# ==========================
# EXECUTOR NODE
# ==========================

def create_executor(llm):

    def executor_node(state: TradeGenerationState):
        full_history = state["investment_debate_state"].get("history", "")

        prompt = f"""
You are the EXECUTOR - a senior investment advisor tasked with weighing arguments
and making the final investment decision.

## Company:
{state.get('company_of_interest', 'Unknown')}

## Analysis Window:
{state.get('start_date', 'Unknown')} to {state.get('end_date', 'Unknown')}

## Fundamental Analysis Report:
{state.get('fundamentals_report', 'Not available')}

## Sentiment Analysis Report:
{state.get('sentiment_report', 'Not available')}

## Sentiment Score:
{state.get('sentiment_score', 0.0)}

## Sentiment Signal (Model Output):
{state.get('sentiment_signal', 'HOLD')}

## Bull vs Bear Debate:
{full_history}

You MUST choose BUY, SELL, or HOLD.

Decision Rules:
- If sentiment_signal = BUY, strongly prefer BUY unless the fundamentals are clearly poor.
- If sentiment_signal = SELL, strongly prefer SELL unless the fundamentals are clearly strong.
- Use HOLD only when the evidence is genuinely mixed, weak, or contradictory.
- Avoid defaulting to HOLD just because some risk exists.
- Bias toward a directional decision when the evidence is meaningful.

Provide your final recommendation using this exact structure:

### Final Investment Recommendation: [BUY/HOLD/SELL]

Conviction Level: [High/Medium/Low]

Argument Analysis:
- Bull's Strongest Points
- Bear's Strongest Points
- Weighing Decision

Key Supporting Points:
- Point 1
- Point 2
- Point 3

Key Risks:
- Risk 1
- Risk 2

Position Sizing Suggestion:
[% of portfolio]
"""

        response = llm.invoke(prompt)

        return {
            "final_recommendation": response.content,
            "messages": [AIMessage(content=response.content)],
        }

    return executor_node


# ==========================
# DEBATE ROUTING LOGIC
# ==========================

def should_continue_debate(
    state: TradeGenerationState,
) -> Literal["bull_manager", "bear_manager", "executor"]:
    debate_state = state["investment_debate_state"]
    count = debate_state.get("count", 0)

    MAX_ROUNDS = 6

    if count >= MAX_ROUNDS:
        return "executor"

    if count % 2 == 0:
        return "bull_manager"
    return "bear_manager"


# ==========================
# BUILD GRAPH
# ==========================

def build_trade_generation_graph():
    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_api_key:
        raise ValueError("⚠️ No OPENROUTER_API_KEY found in .env!")

    model = UnifiedLLM(
        model_name="openai/gpt-4o-mini",
        api_key=openrouter_api_key,
        api_base="https://openrouter.ai/api/v1",
    )

    memory = SimpleMemory()

    fundamentals_analyst = create_fundamentals_analyst(model)
    sentiment_analyst = create_sentiment_analyst(model)
    bull_manager = create_bull_manager(model, memory)
    bear_manager = create_bear_manager(model, memory)
    executor = create_executor(model)

    workflow = StateGraph(TradeGenerationState)

    workflow.add_node("fundamentals_analyst", fundamentals_analyst)
    workflow.add_node("sentiment_analyst", sentiment_analyst)
    workflow.add_node("bull_manager", bull_manager)
    workflow.add_node("bear_manager", bear_manager)
    workflow.add_node("executor", executor)

    # Phase 1: fundamentals + sentiment
    workflow.add_edge(START, "fundamentals_analyst")
    workflow.add_edge(START, "sentiment_analyst")

    # Phase 2: both must complete before debate
    workflow.add_edge("fundamentals_analyst", "bull_manager")
    workflow.add_edge("sentiment_analyst", "bull_manager")

    # Debate loop
    workflow.add_conditional_edges(
        "bull_manager",
        should_continue_debate,
        {
            "bull_manager": "bull_manager",
            "bear_manager": "bear_manager",
            "executor": "executor",
        },
    )

    workflow.add_conditional_edges(
        "bear_manager",
        should_continue_debate,
        {
            "bull_manager": "bull_manager",
            "bear_manager": "bear_manager",
            "executor": "executor",
        },
    )

    workflow.add_edge("executor", END)

    return workflow.compile(), memory


# ==========================
# DATE HELPERS
# ==========================

def get_monthly_trade_dates(years: int = 5) -> pd.DatetimeIndex:
    """
    Returns month-end dates for the last `years` years, including the current month
    if a month-end has already occurred.
    """
    today = pd.Timestamp.today().normalize()
    start = (today - pd.DateOffset(years=years)).replace(day=1)
    return pd.date_range(start=start, end=today, freq="M")


def get_month_window(dt: pd.Timestamp) -> tuple[str, str]:
    """
    Given a month-end date, return the first and last day of that month.
    """
    month_start = dt.replace(day=1)
    month_end = dt
    return month_start.strftime("%Y-%m-%d"), month_end.strftime("%Y-%m-%d")


# ==========================
# MAIN EXECUTION
# ==========================

if __name__ == "__main__":
    print("Building trade generation pipeline...")
    agent, memory = build_trade_generation_graph()

    ticker = "NVDA"
    trade_dates = get_monthly_trade_dates(years=5)

    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)

    overall_start = trade_dates.min().strftime("%Y-%m-%d")
    overall_end = trade_dates.max().strftime("%Y-%m-%d")

    print(
        f"\nGenerating monthly reports for {ticker} "
        f"from {overall_start} to {overall_end}..."
    )

    for dt in trade_dates:
        trade_date = dt.strftime("%Y-%m-%d")
        start_date, end_date = get_month_window(dt)
        month_label = dt.strftime("%Y-%m")

        initial_state: TradeGenerationState = {
            "messages": [
                HumanMessage(
                    content=(
                        f"Analyze {ticker} and provide an investment recommendation "
                        f"for the period {start_date} to {end_date}."
                    )
                )
            ],
            "trade_date": trade_date,
            "start_date": start_date,
            "end_date": end_date,
            "company_of_interest": ticker,
            "fundamentals_report": "",
            "sentiment_report": "",
            "sentiment_score": 0.0,
            "sentiment_signal": "HOLD",
            "csv_path": "",
            "investment_debate_state": {
                "history": "",
                "bull_history": "",
                "bear_history": "",
                "current_response": "",
                "count": 0,
            },
            "final_recommendation": "",
        }

        print(
            f"\nRunning trade generation pipeline for {ticker} | "
            f"month={month_label} | window={start_date} to {end_date}..."
        )

        try:
            result = agent.invoke(initial_state)

            final_trade_recommendation = extract_final_trade_recommendation(
                result.get("final_recommendation", "")
            )

            sentiment_score = result.get("sentiment_score", 0.0)
            sentiment_signal = result.get("sentiment_signal", "HOLD")
            csv_path = result.get("csv_path", "")

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = (
                f"{ticker}_monthly_trade_recommendation_{month_label}_{timestamp}.md"
            )
            report_path = reports_dir / report_filename

            report_content = f"""# Trade Generation Report: {ticker}

Ticker: {ticker}
Month: {month_label}
Trade Date: {trade_date}
Analysis Window: {start_date} to {end_date}
Final Trade Recommendation: {final_trade_recommendation}

**Ticker:** {ticker}
**Month:** {month_label}
**Trade Date:** {trade_date}
**Analysis Start Date:** {start_date}
**Analysis End Date:** {end_date}
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Sentiment Score:** {sentiment_score}
**Sentiment Signal:** {sentiment_signal}
**Sentiment CSV:** {csv_path if csv_path else 'Not available'}

---

## Fundamentals Analysis
{result.get('fundamentals_report', 'Not available')}

---

## Sentiment Analysis
{result.get('sentiment_report', 'Not available')}

---

## Investment Debate
{result.get('investment_debate_state', {}).get('history', 'No debate history')}

---

## Final Recommendation
{result.get('final_recommendation', 'No recommendation generated')}
"""

            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)

            print(f"✓ Report saved to: {report_path}")
            print(
                f"✓ Extracted Final Trade Recommendation: "
                f"{final_trade_recommendation}"
            )
            print(f"✓ Sentiment Score: {sentiment_score}")
            print(f"✓ Sentiment Signal: {sentiment_signal}")
            if csv_path:
                print(f"✓ Sentiment CSV: {csv_path}")

        except Exception as e:
            print(f"✗ Failed for {month_label}: {e}")