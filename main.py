"""STEP D: the API.

Run:  uvicorn main:app --reload     then open http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import ask as rag

state = {}


@asynccontextmanager
async def lifespan(app):
    state["db"] = rag.open_database()
    state["policies"] = rag.list_policies(state["db"])
    yield


app = FastAPI(title="Health Insurance Policy Assistant", lifespan=lifespan)


class Question(BaseModel):
    policy: str
    question: str = Field(min_length=5, max_length=500)


@app.get("/policies")
def policies():
    return state["policies"]


# Plain `def`: the LLM call blocks, so FastAPI runs it in a separate thread.
@app.post("/ask")
def ask(body: Question):
    if body.policy not in state["policies"]:
        raise HTTPException(404, f"Unknown policy. Choose from {state['policies']}")
    try:
        result = rag.answer(state["db"], body.question, body.policy)
    except Exception as error:
        print("LLM error:", error)
        raise HTTPException(503, "The model is not available. Is Ollama running?")
    return {**result, "note": "For information only, not insurance advice."}
