"""All settings in one place."""
import os

LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

POLICY_FOLDER = "policies"
DB_FOLDER = "db"
CHUNK_SIZE = 1000     # characters in each chunk
CHUNK_OVERLAP = 150   # characters shared by neighbouring chunks
TOP_K = 5             # chunks sent to the LLM
REFUSAL = "I don't know based on this policy."


def get_embeddings():
    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(model=EMBED_MODEL, base_url=OLLAMA_URL)


def get_llm():
    from langchain_ollama import ChatOllama
    return ChatOllama(model=LLM_MODEL, base_url=OLLAMA_URL, temperature=0)
