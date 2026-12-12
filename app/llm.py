from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from app.tools import search_jobs_tool

load_dotenv()

# Initialize Gemini
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash"
)

# Bind available tools to Gemini
model_with_tools = model.bind_tools(
    [search_jobs_tool]
)
