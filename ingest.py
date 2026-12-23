"""STEP A: read the PDFs, split them into chunks and store them in Chroma.

Run:  python ingest.py
"""
import re
from collections import Counter
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import settings


def remove_repeated_lines(page_texts):
    """Drop headers and footers: lines found on more than half of the pages."""
    def key(line):
        return re.sub(r"\d+", "#", " ".join(line.split()))  # page 3 = page 4

    counts = Counter(k for text in page_texts
                     for k in {key(line) for line in text.splitlines()})
    limit = len(page_texts) / 2
    return ["\n".join(line for line in text.splitlines() if counts[key(line)] <= limit)
            for text in page_texts]


def load_pages(folder=settings.POLICY_FOLDER):
    """One Document per PDF page, remembering the policy name and page number."""
    pages = []
    for path in sorted(Path(folder).glob("*.pdf")):
        texts = [page.extract_text() or "" for page in PdfReader(path).pages]
        for number, text in enumerate(remove_repeated_lines(texts), start=1):
            text = " ".join(text.split())
            if text:
                pages.append(Document(
                    page_content=text,
                    metadata={"policy": path.stem, "page": number},
                ))
    return pages


def split_pages(pages, size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP):
    """Cut pages into chunks. The splitter prefers to cut at sentence ends."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size, chunk_overlap=overlap, separators=[". ", " ", ""]
    )
    return splitter.split_documents(pages)


def build_database(chunks, folder=None, name="policies"):
    """Embed every chunk and store it. Old data is cleared first."""
    db = Chroma(
        collection_name=name,
        embedding_function=settings.get_embeddings(),
        persist_directory=folder,
        collection_metadata={"hnsw:space": "cosine"},
    )
    db.reset_collection()
    for start in range(0, len(chunks), 100):
        db.add_documents(chunks[start:start + 100])
        print(f"  stored {min(start + 100, len(chunks))}/{len(chunks)}")
    return db


if __name__ == "__main__":
    pages = load_pages()
    if not pages:
        raise SystemExit("No readable text. Put text PDFs (not scans) in policies/.")
    chunks = split_pages(pages)
    print(f"{len(pages)} pages -> {len(chunks)} chunks")
    build_database(chunks, settings.DB_FOLDER)
    print("Done. Policies:", sorted({p.metadata["policy"] for p in pages}))
