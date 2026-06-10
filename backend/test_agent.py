import os
from dotenv import load_dotenv

load_dotenv("/private/data/test-llm-frontend/backend/.env")
os.environ["DATABASE_URL"] = "sqlite:///agent.db" # Use sqlite for testing

from agent import chat_with_agent, LLMDBCallbackHandler
from database import init_db

init_db()

res = chat_with_agent("Hello", [], [], conversation_id=1)
print("Agent response:", res)

from database import SessionLocal, LLMInteractionModel
db = SessionLocal()
records = db.query(LLMInteractionModel).all()
print("DB Records:", len(records))
for r in records:
    print(r.prompt)
    print(r.response)
