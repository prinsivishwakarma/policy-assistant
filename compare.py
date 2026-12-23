"""Before/after test: does removing repeated page headers improve the search?

Run:  python compare.py
"""
import ingest
from ask import search
from evaluate import found_page, load_questions

SIZES = [(500, 75), (1000, 150)]
clean = ingest.remove_repeated_lines


def score(rows, size, overlap, keep_headers):
    # "Before" = put the headers back by switching the cleaning step off.
    ingest.remove_repeated_lines = (lambda texts: texts) if keep_headers else clean
    chunks = ingest.split_pages(ingest.load_pages(), size, overlap)
    db = ingest.build_database(chunks, name=f"cmp-{size}-{keep_headers}")
    results = []
    for use_filter in (False, True):
        missed = [r for r in rows if not found_page(
            search(db, r["question"], r["policy"] if use_filter else None), r)]
        results.append((len(rows) - len(missed), missed))
    return results


if __name__ == "__main__":
    rows = [r for r in load_questions() if r["page"]]
    table = []
    for size, overlap in SIZES:
        for keep_headers in (True, False):
            off, on = score(rows, size, overlap, keep_headers)
            table.append((size, "before" if keep_headers else "after", off, on))
    n = len(rows)
    print(f"\nRight page found, out of {n} questions")
    print(f"{'chunk':>6} {'headers fix':>12} {'filter OFF':>11} {'filter ON':>10}")
    for size, label, off, on in table:
        print(f"{size:>6} {label:>12} {off[0]:>8}/{n} {on[0]:>7}/{n}")
    print("\nMissed with filter ON:")
    for size, label, _, on in table:
        for r in on[1]:
            print(f"  {size} {label}: {r['policy']} | {r['question']}")
