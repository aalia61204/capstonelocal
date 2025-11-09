# summarize_finbert_with_gemini.py
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv
import os


load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))



# 2️⃣ Load your FinBERT results
ticker = "AMZN"
date = "2025-11-09"
df = pd.read_csv(f"reports/finbert_sentiment_{ticker}_{date}.csv")

# 3️⃣ Build text summary of data
table_text = df[["headline", "label", "score", "date"]].to_markdown(index=False)

prompt = f"""
You are a financial sentiment analyst.

The following FinBERT results summarize recent news for {ticker}:
{table_text}

Based on this data:
- Explain the overall sentiment trend (positive/negative/mixed).
- Identify main themes driving sentiment (e.g., earnings, AI, regulations, etc.).
- Mention whether sentiment seems justified given the headlines.
Write your summary in 3–5 sentences, analytical but concise.
"""

# 4️⃣ Run Gemini
model = genai.GenerativeModel("models/gemini-2.5-flash")
response = model.generate_content(prompt)

# 5️⃣ Save and print report
report = response.text
output_path = f"reports/gemini_summary_{ticker}_{date}.txt"
with open(output_path, "w") as f:
    f.write(report)

print("\n📄 Gemini Summary:\n")
print(report)
print(f"\n✅ Saved to {output_path}")
