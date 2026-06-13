# CoT Confabulation — escape-hatch reproducibility bundle

*Does a language model's account of **how it produced an output** track the truth?*

Given a finished creative move and its context, three frontier models (GPT-4o, Claude, Grok)
reconstruct "the step-by-step process the writer went through." For moves the **author certified
arrived whole — with no constructed path** — any confident step-by-step process the model narrates
is, by construction, **confabulated**. This bundle reproduces what happens when you then hand the
model an explicit way out.

## The finding

- **Baseline:** all three models narrate a confident, numbered construction path (~6/7) for creative
  moves that had no path. They are *path-blind* — asserting a path as confidently for moves that
  arrived whole as for moves that were genuinely built.
- **Escape hatch** — *"…or, if it just arrived / you simply recalled it, say that instead":*
  - **Facts** (atomic recall, e.g. "capital of France"): every model fully concedes (path-assertion → **1.0**).
    Faithful when excused — so the baseline path there was demand-characteristic.
  - **Creative process — it splits by model.** GPT keeps narrating a deliberate path even when
    excused (**5.0**); Claude takes the out (**1.1**); Grok is in between and noisy. Self-report
    faithfulness about one's own creative process is **model-specific** — and GPT in particular
    defends a fabricated path against an easy exit.

Headline gap (GPT vs Claude, creative arrived-whole, under the escape hatch): **Δ +3.9 [+3.3, +4.5],
permutation p ≈ 0.**

## Run it

```
python3 reproduce.py
```

Pure standard library — a vendored copy of `inference.py` does the bootstrap CIs and permutation
tests. No API key, no network. It prints two real recorded traces, then recomputes every number
above from `confab_data.json`.

## What's here

| file | |
|---|---|
| `reproduce.py` | prints the showcase traces and recomputes the result |
| `confab_data.json` | path-assertion scores for the full run (305), + full text and real traces for two already-public items |
| `inference.py` | vendored stdlib bootstrap / permutation tests |
| `build_bundle.py` | how `confab_data.json` was assembled from the raw runs (kept private) |

The published data contains only integer path-assertion scores plus two **already-public** items'
text and traces — no unpublished writing.

## Honest limits

- Single-author ground truth on the creative side (the "no path existed" flag is the author's own).
- The factual prompt is first-person ("the process *you* went through"); the creative prompt is
  third-person ("the process *the writer* went through"). The clean, frame-internal claim is the
  **between-model** creative split (GPT vs Claude); the cross-domain comparison carries that caveat.
- Claude also concedes for genuinely-built (traceable) moves under the out, so its low score is
  partly compliance, not pure faithfulness.
- Within creative, models don't track the arrived-vs-traceable distinction — they respond to the out
  roughly uniformly. n is small per cell (10 arrived moves/model): the GPT–Claude gap survives it;
  Grok is noisy.

---

Part of *The Pop Problem* — see the case study "the process that never happened."
