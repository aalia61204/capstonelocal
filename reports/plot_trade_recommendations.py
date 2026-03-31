# import os
# import re
# import sys
# from typing import List, Dict, Optional, Tuple

# import pandas as pd
# import requests
# from dotenv import load_dotenv


# load_dotenv()

# ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
# if not ALPHAVANTAGE_API_KEY:
#     raise ValueError("No ALPHAVANTAGE_API_KEY found in .env")

# REPORT_EXTENSIONS = {".md", ".markdown"}
# VALID_RECOMMENDATIONS = {"buy", "sell", "hold"}


# def find_report_files(report_folder: str) -> List[str]:
#     files = []
#     for name in os.listdir(report_folder):
#         path = os.path.join(report_folder, name)
#         if os.path.isfile(path) and os.path.splitext(name)[1].lower() in REPORT_EXTENSIONS:
#             files.append(path)
#     return sorted(files)


# def extract_ticker_from_text(text: str) -> Optional[str]:
#     patterns = [
#         r"Ticker\s*:\s*([A-Z.\-]+)",
#         r"Company of Interest\s*:\s*([A-Z.\-]+)",
#         r"Symbol\s*:\s*([A-Z.\-]+)",
#         r"#\s*Trade Generation Report:\s*([A-Z.\-]+)",
#     ]
#     for pattern in patterns:
#         m = re.search(pattern, text, flags=re.IGNORECASE)
#         if m:
#             return m.group(1).strip().upper()
#     return None


# def extract_date_and_recommendation(text: str) -> Tuple[Optional[str], Optional[str]]:
#     date_patterns = [
#         r"\bDate\s*:\s*(\d{4}-\d{2}-\d{2})",
#         r"\bTrade Date\s*:\s*(\d{4}-\d{2}-\d{2})",
#         r"\*\*Trade Date:\*\*\s*(\d{4}-\d{2}-\d{2})",
#     ]
#     rec_patterns = [
#         r"\bFinal\s*Trade\s*Recommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
#         r"\bTrade\s*Recommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
#         r"\bRecommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
#     ]

#     found_date = None
#     found_rec = None

#     for pattern in date_patterns:
#         m = re.search(pattern, text, flags=re.IGNORECASE)
#         if m:
#             found_date = m.group(1).strip()
#             break

#     for pattern in rec_patterns:
#         m = re.search(pattern, text, flags=re.IGNORECASE)
#         if m:
#             found_rec = m.group(1).strip().capitalize()
#             break

#     return found_date, found_rec


# def parse_report_file(path: str) -> Optional[Dict]:
#     with open(path, "r", encoding="utf-8") as f:
#         text = f.read()

#     ticker = extract_ticker_from_text(text)
#     date_str, recommendation = extract_date_and_recommendation(text)

#     if not ticker or not date_str or not recommendation:
#         return None

#     if recommendation.lower() not in VALID_RECOMMENDATIONS:
#         return None

#     return {
#         "report_file": os.path.basename(path),
#         "ticker": ticker,
#         "date": date_str,
#         "recommendation": recommendation,
#     }


# def get_daily_prices(ticker: str, outputsize: str = "compact") -> pd.DataFrame:
#     url = "https://www.alphavantage.co/query"
#     params = {
#         "function": "TIME_SERIES_DAILY",
#         "symbol": ticker,
#         "outputsize": outputsize,
#         "apikey": ALPHAVANTAGE_API_KEY,
#     }

#     response = requests.get(url, params=params, timeout=30)
#     response.raise_for_status()
#     data = response.json()

#     if "Note" in data:
#         raise RuntimeError(f"Alpha Vantage rate limit for {ticker}: {data['Note']}")
#     if "Information" in data:
#         raise RuntimeError(f"Alpha Vantage info message for {ticker}: {data['Information']}")
#     if "Error Message" in data:
#         raise RuntimeError(f"Alpha Vantage API error for {ticker}: {data['Error Message']}")

#     ts = data.get("Time Series (Daily)")
#     if not ts:
#         raise RuntimeError(f"No daily price data returned for {ticker}. Full response: {data}")

#     rows = []
#     for date_str, values in ts.items():
#         close_price = float(values["4. close"])
#         rows.append(
#             {
#                 "date": pd.to_datetime(date_str),
#                 "close": close_price,
#                 "adjusted_close": close_price,
#                 "volume": float(values["5. volume"]),
#             }
#         )

#     return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


# def match_to_trading_day(price_df: pd.DataFrame, target_date: str) -> Optional[pd.Series]:
#     td = pd.to_datetime(target_date).normalize()
#     eligible = price_df[price_df["date"] <= td].sort_values("date")
#     if eligible.empty:
#         return None
#     return eligible.iloc[-1]


# def build_plot_dataframe(parsed_reports: List[Dict], price_df: pd.DataFrame) -> pd.DataFrame:
#     plot_df = price_df.copy()
#     plot_df["recommendation"] = "Hold"
#     plot_df["source_report"] = ""
#     plot_df["report_date"] = pd.NaT

#     for item in parsed_reports:
#         matched_row = match_to_trading_day(price_df, item["date"])
#         if matched_row is None:
#             continue

#         matched_date = matched_row["date"]
#         idx = plot_df.index[plot_df["date"] == matched_date]
#         if len(idx) == 0:
#             continue

#         plot_df.loc[idx, "recommendation"] = item["recommendation"]
#         plot_df.loc[idx, "source_report"] = item["report_file"]
#         plot_df.loc[idx, "report_date"] = pd.to_datetime(item["date"])

#     return plot_df


# def main():
#     report_folder = sys.argv[1] if len(sys.argv) > 1 else "reports"

#     if not os.path.isdir(report_folder):
#         raise FileNotFoundError(f"Report folder not found: {report_folder}")

#     report_files = find_report_files(report_folder)
#     if not report_files:
#         raise FileNotFoundError(f"No markdown reports found in {report_folder}")

#     parsed = []
#     for path in report_files:
#         item = parse_report_file(path)
#         if item is not None:
#             parsed.append(item)

#     if not parsed:
#         raise ValueError(
#             "No valid reports found. Reports must contain:\n"
#             "Ticker: AAPL\n"
#             "Date: YYYY-MM-DD\n"
#             "Final Trade Recommendation: BUY/SELL/HOLD"
#         )

#     parsed_df = pd.DataFrame(parsed)
#     print("\nParsed report signals:")
#     print(parsed_df)

#     for ticker, group in parsed_df.groupby("ticker"):
#         print(f"\nProcessing {ticker}...")
#         price_df = get_daily_prices(ticker, outputsize="compact")
#         plot_df = build_plot_dataframe(group.to_dict(orient="records"), price_df)

#         csv_path = os.path.join(report_folder, f"plot_data_{ticker}.csv")
#         plot_df.to_csv(csv_path, index=False)
#         print(f"Saved CSV: {csv_path}")


# if __name__ == "__main__":
#     main()
import os
import re
import sys
from typing import List, Dict, Optional, Tuple

import pandas as pd
import requests
import matplotlib.pyplot as plt
from dotenv import load_dotenv


load_dotenv()

ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
if not ALPHAVANTAGE_API_KEY:
    raise ValueError("No ALPHAVANTAGE_API_KEY found in .env")

REPORT_EXTENSIONS = {".md", ".markdown"}
VALID_RECOMMENDATIONS = {"buy", "sell", "hold"}


def find_report_files(report_folder: str) -> List[str]:
    files = []
    for name in os.listdir(report_folder):
        path = os.path.join(report_folder, name)
        if os.path.isfile(path) and os.path.splitext(name)[1].lower() in REPORT_EXTENSIONS:
            files.append(path)
    return sorted(files)


def extract_ticker_from_text(text: str) -> Optional[str]:
    patterns = [
        r"Ticker\s*:\s*([A-Z.\-]+)",
        r"Company of Interest\s*:\s*([A-Z.\-]+)",
        r"Symbol\s*:\s*([A-Z.\-]+)",
        r"#\s*Trade Generation Report:\s*([A-Z.\-]+)",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip().upper()
    return None


def extract_date_and_recommendation(text: str) -> Tuple[Optional[str], Optional[str]]:
    date_patterns = [
        r"\bDate\s*:\s*(\d{4}-\d{2}-\d{2})",
        r"\bTrade Date\s*:\s*(\d{4}-\d{2}-\d{2})",
        r"\*\*Trade Date:\*\*\s*(\d{4}-\d{2}-\d{2})",
    ]
    rec_patterns = [
        r"\bFinal\s*Trade\s*Recommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
        r"\bTrade\s*Recommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
        r"\bRecommendation\s*:\s*(BUY|SELL|HOLD|Buy|Sell|Hold)\b",
    ]

    found_date = None
    found_rec = None

    for pattern in date_patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            found_date = m.group(1).strip()
            break

    for pattern in rec_patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            found_rec = m.group(1).strip().capitalize()
            break

    return found_date, found_rec


def parse_report_file(path: str) -> Optional[Dict]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    ticker = extract_ticker_from_text(text)
    date_str, recommendation = extract_date_and_recommendation(text)

    if not ticker or not date_str or not recommendation:
        return None

    if recommendation.lower() not in VALID_RECOMMENDATIONS:
        return None

    return {
        "report_file": os.path.basename(path),
        "ticker": ticker,
        "date": date_str,
        "recommendation": recommendation,
    }


def get_daily_prices(ticker: str, outputsize: str = "compact") -> pd.DataFrame:
    url = "https://www.alphavantage.co/query"
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": ticker,
        "outputsize": outputsize,
        "apikey": ALPHAVANTAGE_API_KEY,
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    if "Note" in data:
        raise RuntimeError(f"Alpha Vantage rate limit for {ticker}: {data['Note']}")
    if "Information" in data:
        raise RuntimeError(f"Alpha Vantage info message for {ticker}: {data['Information']}")
    if "Error Message" in data:
        raise RuntimeError(f"Alpha Vantage API error for {ticker}: {data['Error Message']}")

    ts = data.get("Time Series (Daily)")
    if not ts:
        raise RuntimeError(f"No daily price data returned for {ticker}. Full response: {data}")

    rows = []
    for date_str, values in ts.items():
        close_price = float(values["4. close"])
        rows.append(
            {
                "date": pd.to_datetime(date_str),
                "close": close_price,
                "adjusted_close": close_price,
                "volume": float(values["5. volume"]),
            }
        )

    return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


def match_to_trading_day(price_df: pd.DataFrame, target_date: str) -> Optional[pd.Series]:
    td = pd.to_datetime(target_date).normalize()
    eligible = price_df[price_df["date"] <= td].sort_values("date")
    if eligible.empty:
        return None
    return eligible.iloc[-1]


def build_plot_dataframe(parsed_reports: List[Dict], price_df: pd.DataFrame) -> pd.DataFrame:
    plot_df = price_df.copy()
    plot_df["recommendation"] = ""
    plot_df["source_report"] = ""
    plot_df["report_date"] = pd.NaT

    for item in parsed_reports:
        matched_row = match_to_trading_day(price_df, item["date"])
        if matched_row is None:
            continue

        matched_date = matched_row["date"]
        idx = plot_df.index[plot_df["date"] == matched_date]
        if len(idx) == 0:
            continue

        plot_df.loc[idx, "recommendation"] = item["recommendation"]
        plot_df.loc[idx, "source_report"] = item["report_file"]
        plot_df.loc[idx, "report_date"] = pd.to_datetime(item["date"])

    return plot_df


def plot_price_with_decisions(plot_df: pd.DataFrame, ticker: str, output_path: str) -> None:
    plt.figure(figsize=(14, 7))
    plt.plot(plot_df["date"], plot_df["close"], label=f"{ticker} Close Price")

    buy_df = plot_df[plot_df["recommendation"].str.lower() == "buy"]
    sell_df = plot_df[plot_df["recommendation"].str.lower() == "sell"]
    hold_df = plot_df[plot_df["recommendation"].str.lower() == "hold"]

    if not buy_df.empty:
        plt.scatter(buy_df["date"], buy_df["close"], marker="^", s=120, label="BUY")
    if not sell_df.empty:
        plt.scatter(sell_df["date"], sell_df["close"], marker="v", s=120, label="SELL")
    if not hold_df.empty:
        plt.scatter(hold_df["date"], hold_df["close"], marker="o", s=70, label="HOLD")

    plt.title(f"{ticker} Price vs Trade Recommendations")
    plt.xlabel("Date")
    plt.ylabel("Close Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


def main():
    report_folder = sys.argv[1] if len(sys.argv) > 1 else "reports"

    if not os.path.isdir(report_folder):
        raise FileNotFoundError(f"Report folder not found: {report_folder}")

    report_files = find_report_files(report_folder)
    if not report_files:
        raise FileNotFoundError(f"No markdown reports found in {report_folder}")

    parsed = []
    for path in report_files:
        item = parse_report_file(path)
        if item is not None:
            parsed.append(item)

    if not parsed:
        raise ValueError(
            "No valid reports found. Reports must contain:\n"
            "Ticker: AAPL\n"
            "Date: YYYY-MM-DD\n"
            "Final Trade Recommendation: BUY/SELL/HOLD"
        )

    parsed_df = pd.DataFrame(parsed)
    print("\nParsed report signals:")
    print(parsed_df)

    for ticker, group in parsed_df.groupby("ticker"):
        print(f"\nProcessing {ticker}...")
        price_df = get_daily_prices(ticker, outputsize="full")
        plot_df = build_plot_dataframe(group.to_dict(orient="records"), price_df)

        min_report_date = pd.to_datetime(group["date"]).min() - pd.Timedelta(days=5)
        max_report_date = pd.to_datetime(group["date"]).max() + pd.Timedelta(days=5)
        plot_df = plot_df[(plot_df["date"] >= min_report_date) & (plot_df["date"] <= max_report_date)].copy()

        csv_path = os.path.join(report_folder, f"plot_data_{ticker}.csv")
        plot_df.to_csv(csv_path, index=False)
        print(f"Saved CSV: {csv_path}")

        png_path = os.path.join(report_folder, f"price_vs_recommendations_{ticker}.png")
        plot_price_with_decisions(plot_df, ticker, png_path)
        print(f"Saved plot: {png_path}")


if __name__ == "__main__":
    main()