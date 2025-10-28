# test_gemini.py
import google.generativeai as genai
from dotenv import load_dotenv
import os

# 1️⃣ Load .env file
load_dotenv()

# 2️⃣ Get the key
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise ValueError("❌ GOOGLE_API_KEY not found in .env file!")

# 3️⃣ Configure the Gemini client
genai.configure(api_key=api_key)

# 4️⃣ Pick a model (you can use gemini-2.5-flash or gemini-2.5-pro)
model = genai.GenerativeModel("gemini-2.5-flash")

# 5️⃣ Generate a simple message
response = model.generate_content("what country is new york in")

# 6️⃣ Print the response
print("\n✅ Gemini API test successful:\n")
print(response.text)
