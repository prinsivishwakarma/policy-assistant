# Health Insurance Policy Assistant

Ask a question about a health insurance policy and get an answer from the policy text, with page references. If the policy does not say, it replies "I don't know".

For information only, not insurance advice. Always check the policy itself.

![API answering a room rent question](demo.png)

## How it works

1. `ingest.py` reads the PDFs, removes headers that repeat on most pages, splits the text into chunks of up to 1,000 characters and stores them in Chroma.
2. `ask.py` finds the 5 closest chunks, only in the policy the user chose.
3. A local model (Mistral, through Ollama) answers from those chunks.
4. `main.py` serves this as a FastAPI endpoint, `POST /ask`.

Embeddings: nomic-embed-text. Everything runs on a laptop, with no API key.

## Run it (Windows Command Prompt)

Install Python 3.12 and Ollama. Save the three PDFs below in `policies/` as `new_india.pdf`, `icici.pdf` and `niva_bupa.pdf`. Then:

    py -3.12 -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    ollama pull mistral
    ollama pull nomic-embed-text
    set LLM_MODEL=mistral
    python ingest.py
    python ask.py icici "Is there a limit on room rent?"
    uvicorn main:app --reload

Then open http://localhost:8000/docs. A Dockerfile is included, but I have not tested it yet.

## Policies used

These may not be the insurers' newest versions. The PDFs are not in this repository.

- [New India Assurance, Arogya Sanjeevani](https://www.newindia.co.in/assets/docs/know-more/health/arogya-sanjeevani/POLICY%20CLAUSES%20Arogya%20Sanjeevani.pdf)
- [ICICI Lombard, Health AdvantEdge](https://www.icicilombard.com/docs/default-source/apps/healthadvantedge/assets/pdf/policy-wording.pdf)
- [Niva Bupa, Health Companion](https://www.nivabupa.com/content/dam/nivabupa/PDF/updated-policy-wording/health-companion-policy-wording.pdf)

## Results

The test set has 20 questions: 15 the policies answer and 5 they do not.

### Search: was the right page found? (`python compare.py`)

| Chunk size | Repeated headers | All policies searched | Only the chosen policy |
| --- | --- | --- | --- |
| 500 | Kept | 8/15 | 13/15 |
| 500 | Removed | 9/15 | 15/15 |
| 1000 | Kept | 6/15 | 14/15 |
| 1000 | Removed | 7/15 | **15/15** |

### Answers: were they right? (`python evaluate.py --answers`)

| | Mistral judging its own answers | Manual check against the PDFs |
| --- | --- | --- |
| Correct | 13/15 | 5/15 fully correct |
| Partly correct | - | 5/15 |
| Wrong | 2/15 | 5/15 |
| Correctly said "I don't know" | 5/5 | 5/5 |

The right page was found every time, but the answers were much weaker. The judge missed this: it passed 5 partly correct answers and 3 wrong ones.

## What failed, and why

- **Room rent (fixed).** Two models gave an optional add-on as the normal rule. The correct rule was not in the retrieved chunks, because a long company header filled about half of its chunk. Removing repeated headers fixed it.
- **Maternity, Niva Bupa.** The answer says childbirth is covered, but it is excluded. The chunk lists maternity costs without the "Exclusions" heading, which is on an earlier page, so the model read an exclusion as a benefit.
- **Adventure sports, ICICI.** The policy excludes only people who take part "as a professional". The answer left out that condition.
- **Days covered before admission, New India.** The correct answer is 30 days. The model gave the notice period for informing the insurer instead.
- **Page references.** Some answers cite the wrong page, so page numbers should come from the code, not the model.

## Limits and next steps

- 20 questions is a small test, and it was also used while improving the system. New questions are needed for a fair final score.
- Next: add the section heading to every chunk, return page numbers from the code, and use a stronger, separate model as the judge.

## Credits

I started from AI-generated code (Claude), which also helped draft the test questions and review the answers. I ran the system and the experiments on my own laptop and checked the results against the policies.
