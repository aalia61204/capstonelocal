import os
import sys
import pandas as pd
import matplotlib.pyplot as plt


def plot_price_with_signals(
    csv_path: str,
    ticker: str = "AAPL",
    forward_days: int = 5,
    output_png: str = None
):
    """
    Graph 1:
    - price line
    - Buy / Sell / Hold markers
    - forward return annotations for Buy/Sell points

    Expected CSV columns:
    - date
    - recommendation
    - adjusted_close or close
    """

    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    df = pd.read_csv(csv_path)

    required_cols = {"date", "recommendation"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"CSV must contain columns: {required_cols}")

    price_col = "adjusted_close" if "adjusted_close" in df.columns else "close"
    if price_col not in df.columns:
        raise ValueError("CSV must contain either 'adjusted_close' or 'close'.")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    df["recommendation"] = df["recommendation"].astype(str).str.strip().str.capitalize()
    df = df[df["recommendation"].isin(["Buy", "Sell", "Hold"])].copy()

    # forward return after N trading days
    df["future_price"] = df[price_col].shift(-forward_days)
    df["forward_return"] = (df["future_price"] - df[price_col]) / df[price_col]

    buy_df = df[df["recommendation"] == "Buy"]
    sell_df = df[df["recommendation"] == "Sell"]
    hold_df = df[df["recommendation"] == "Hold"]

    plt.figure(figsize=(14, 6))
    plt.plot(df["date"], df[price_col], linewidth=2, label="Price")

    if not buy_df.empty:
        plt.scatter(
            buy_df["date"],
            buy_df[price_col],
            marker="^",
            s=150,
            label="Buy"
        )

    if not sell_df.empty:
        plt.scatter(
            sell_df["date"],
            sell_df[price_col],
            marker="v",
            s=150,
            label="Sell"
        )

    if not hold_df.empty:
        plt.scatter(
            hold_df["date"],
            hold_df[price_col],
            marker="o",
            s=18,
            alpha=0.18,
            label="Hold"
        )

    # annotate only buy/sell signals
    signal_df = df[df["recommendation"].isin(["Buy", "Sell"])].copy()

    for _, row in signal_df.iterrows():
        if pd.notna(row["forward_return"]):
            label = f"{row['forward_return'] * 100:.1f}%"
            plt.text(
                row["date"],
                row[price_col] * 1.01,
                label,
                fontsize=9,
                ha="center"
            )

    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.title(f"{ticker} Price with Buy/Sell Signals ({forward_days}-Day Forward Return)")
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()

    if output_png:
        plt.savefig(output_png, dpi=300, bbox_inches="tight")
        print(f"Saved plot: {output_png}")

    plt.close()


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "reports/plot_data_AAPL.csv"
    ticker = sys.argv[2] if len(sys.argv) > 2 else "AAPL"
    forward_days = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    output_png = sys.argv[4] if len(sys.argv) > 4 else f"reports/graph1_{ticker}.png"

    plot_price_with_signals(
        csv_path=csv_path,
        ticker=ticker,
        forward_days=forward_days,
        output_png=output_png
    )


if __name__ == "__main__":
    main()