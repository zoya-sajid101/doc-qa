import os
from dotenv import load_dotenv

load_dotenv()

print("GEMINI key loaded:", bool(os.getenv("GEMINI_API_KEY")))
print("GROQ key loaded:", bool(os.getenv("GROQ_API_KEY")))

from langchain_google_genai import GoogleGenerativeAIEmbeddings

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001",
    google_api_key=os.getenv("GEMINI_API_KEY")
)
vec = embeddings.embed_query("hello world")
print(f"Gemini OK, vector dim = {len(vec)}")

from langchain_groq import ChatGroq

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY")
)
resp = llm.invoke("Reply with exactly: OK")
print(f"Groq OK, response = {resp.content}")