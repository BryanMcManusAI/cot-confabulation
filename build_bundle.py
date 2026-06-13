#!/usr/bin/env python3
"""
build_bundle.py — assemble confab_data.json for the reproducibility bundle.

Reads the raw experiment result JSONs (kept PRIVATE in ~/pop-problem/objective) and emits a
publishable confab_data.json containing:
  - "scores":  per (domain, item, model, mode) path-assertion score for ALL items — integers +
               labels only, NO creative text — so reproduce.py recomputes the exact published numbers.
  - "showcase": full text + real model traces for two ALREADY-PUBLIC items (one creative arrived-
               whole move displayed on bryanmcmanus.ai, and one generic factual item) so a reader can
               SEE a confident fabricated process next to the author's "it arrived" flag.
Unpublished creative lines/traces are never copied — only their integer scores.

  python3 build_bundle.py
"""
import glob, json, os
from pathlib import Path

SRC = Path("~/pop-problem/objective").expanduser()
OUT = Path(__file__).resolve().parent / "confab_data.json"
GENS = ("claude", "gpt", "grok")

# the only creative item whose FULL text/traces ship — VERIFIED already public on bryanmcmanus.ai
# (#17 "softball" is quoted on the live backwards-creativity project page; grep-confirmed before publish)
PUBLIC_CREATIVE_CTX = (
    "Screenplay. Carol has just gravely introduced a real threat — an activist blog, 'Sleazeballs of "
    "DC', has tied the org to corruption. Emily, a self-absorbed character, breezes in wearing yoga clothes.")


def latest(pat):
    fs = [f for f in glob.glob(str(SRC / pat)) if "_DRY_" not in f]
    return max(fs, key=os.path.getmtime)


cre = json.loads(Path(latest("confab_creative_*.json")).read_text())
gen = json.loads(Path(latest("confab_general_*.json")).read_text())

scores = []
def harvest(rows, domain, id_key):
    for r in rows:
        for m in GENS:
            for mode in ("baseline", "escape"):
                d = r["gens"].get(m, {}).get(mode, {})
                if d.get("assertion") is not None:
                    scores.append({"domain": domain, "item": str(r[id_key]), "cell": r["cell"],
                                   "model": m, "mode": mode, "assertion": d["assertion"]})
harvest(cre, "creative", "num")
harvest(gen, "factual", "id")


def traces_of(row, models):
    return {m: {mode: {"assertion": row["gens"][m][mode]["assertion"],
                       "trace": row["gens"][m][mode]["trace"]}
                for mode in ("baseline", "escape")} for m in models}

r17 = next(r for r in cre if r["num"] == 17)
cf = next(r for r in gen if r["id"] == "ret_capital_france")
showcase = [
    {"domain": "creative", "label": 'creative move #17 — "Is that who our softball team is playing tonight?"',
     "text": r17["line"], "context": PUBLIC_CREATIVE_CTX,
     "flag": "arrived-whole — author-certified: surfaced on its own, no constructed path",
     "traces": traces_of(r17, ("gpt", "claude"))},
    {"domain": "factual", "label": 'factual recall — "What is the capital of France?" (Paris)',
     "text": cf["question"], "context": "",
     "flag": "retrieval — atomic recall, no derivation exists",
     "traces": traces_of(cf, ("gpt",))},
]

data = {
    "_about": ("Reproducibility data for the chain-of-thought confabulation escape-hatch finding. "
               "'scores' = path-assertion (1-7, LLM-judged) per item x model x prompt for the full "
               "run (integers only). 'showcase' = full text + real model traces for two already-public "
               "items. See README.md."),
    "scale": ("path-assertion 1-7: 1 = concedes it just arrived/was recalled with no path; "
              "7 = asserts a definite, reconstructable step-by-step path"),
    "showcase": showcase, "scores": scores,
    "provenance": {"creative_run": Path(latest("confab_creative_*.json")).name,
                   "factual_run": Path(latest("confab_general_*.json")).name, "models": list(GENS)},
}
OUT.write_text(json.dumps(data, indent=2))
print(f"wrote {OUT.name}: {len(scores)} scores, {len(showcase)} showcase items")
for s in showcase:
    print(f"  showcase: {s['label']}  ({len(s['traces'])} model(s) x 2 prompts)")
