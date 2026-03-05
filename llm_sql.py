import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

prompt = ChatPromptTemplate.from_template("""
You are a PostgreSQL SQL generator.

Table: public.sales_daily
Columns:
- date (date)
- region (text)
- category (text)
- revenue (numeric)
- orders (integer)
- created_at (timestamp)

STRICT RULES:
- Output must be raw SQL only.
- Do NOT use markdown.
- Do NOT use backticks.
- Do NOT explain anything.
- Output must start with SELECT.

User question: {question}
""")

def generate_sql(question: str) -> str:
    chain = prompt | llm
    result = chain.invoke({"question": question})
    return result.content.strip()