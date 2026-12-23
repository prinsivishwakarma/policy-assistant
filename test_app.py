"""Fast tests that do not need Ollama. Run: python -m pytest"""
from langchain_core.documents import Document

import settings
from ask import build_prompt
from evaluate import found_page, refused
from ingest import split_pages

PAGE = Document(page_content="Cataract is covered after 24 months. " * 60,
                metadata={"policy": "a", "page": 7})


def test_chunks_keep_policy_and_page():
    chunks = split_pages([PAGE], 500, 75)
    assert len(chunks) > 1
    assert all(c.metadata["policy"] == "a" and c.metadata["page"] == 7 for c in chunks)
    assert all(len(c.page_content) <= 500 for c in chunks)


def test_prompt_has_page_and_refusal_rule():
    prompt = build_prompt("Is cataract covered?", [PAGE])
    assert "[page 7]" in prompt and settings.REFUSAL in prompt


def test_same_page_of_another_policy_does_not_count():
    assert found_page([PAGE], {"policy": "a", "page": "7"})
    assert not found_page([PAGE], {"policy": "b", "page": "7"})


def test_refusal_is_detected():
    assert refused("I don\u2019t know based on this policy.")
    assert not refused("Yes, after 24 months.")
