"""STEP C: measure how well it works.

Run:  python evaluate.py            search test (which settings find the right page?)
      python evaluate.py --answers  answer test (LLM-as-a-judge, slower)

eval/questions.csv columns: policy, question, page, expected
For a question the policy cannot answer, leave page and expected empty.
"""
import csv
import sys

import settings
from ask import answer, open_database, search
from ingest import build_database, load_pages, split_pages

SIZES = [(500, 75), (1000, 150)]  # (chunk size, overlap) in characters

JUDGE = """Compare the answer with the correct answer.
Reply with one word. PASS if it has the same facts and numbers and adds nothing
that contradicts them. Otherwise FAIL.

Question: {question}
Correct answer: {expected}
Answer: {given}
Verdict:"""


def load_questions():
    with open("eval/questions.csv", encoding="utf-8-sig", newline="") as file:
        return [{k: (v or "").strip() for k, v in row.items() if k}
                for row in csv.DictReader(file)]


def found_page(chunks, row):
    return any(c.metadata["policy"] == row["policy"]
               and c.metadata["page"] == int(row["page"]) for c in chunks)


def test_search(rows):
    pages = load_pages()
    for size, overlap in SIZES:
        db = build_database(split_pages(pages, size, overlap), name=f"eval-{size}")
        for use_filter in (False, True):
            missed = [r for r in rows if not found_page(
                search(db, r["question"], r["policy"] if use_filter else None), r)]
            hits = len(rows) - len(missed)
            print(f"\nchunk {size}, policy filter {'ON ' if use_filter else 'OFF'}: "
                  f"right page found {hits}/{len(rows)} = {hits / len(rows):.0%}")
            for row in missed:
                print("   missed:", row["policy"], "|", row["question"])


def refused(text):
    return "i don't know" in text.lower().replace("\u2019", "'")


def test_answers(rows):
    db, llm = open_database(), settings.get_llm()
    score = {"answered correctly": [0, 0], "refused correctly": [0, 0]}
    for row in rows:
        given = answer(db, row["question"], row["policy"])["answer"]
        if row["page"]:
            verdict = llm.invoke(JUDGE.format(given=given, **row)).content
            ok, kind = verdict.strip().upper().startswith("PASS"), "answered correctly"
        else:
            ok, kind = refused(given), "refused correctly"
        score[kind][0] += ok
        score[kind][1] += 1
        print(f"\n[{'PASS' if ok else 'FAIL'}] {row['question']}\n   {given}")
    print()
    for kind, (good, total) in score.items():
        print(f"{kind}: {good}/{total}")
    print("Check every verdict yourself. The judge can be wrong too.")


if __name__ == "__main__":
    questions = load_questions()
    known = {p.metadata["policy"] for p in load_pages()}
    wrong = {r["policy"] for r in questions} - known
    if wrong:
        raise SystemExit(f"Unknown policy in questions.csv: {wrong}. Use: {known}")
    if "--answers" in sys.argv:
        test_answers(questions)
    else:
        test_search([r for r in questions if r["page"]])
