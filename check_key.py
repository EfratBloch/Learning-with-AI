"""Quick check that the Gemini key in .env works.

Run:  python check_key.py
"""
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()  # reads the .env file into environment variables

if not os.getenv("GOOGLE_API_KEY") or "your-" in os.getenv("GOOGLE_API_KEY", ""):
    raise SystemExit("GOOGLE_API_KEY is missing. Copy .env.example to .env and put your key there.")

model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
llm = ChatGoogleGenerativeAI(model=model_name)

reply = llm.invoke("Answer in one short sentence: what is Python?")
print(f"Model: {model_name}")
print("Reply:", reply.content)
print("The key works.")
