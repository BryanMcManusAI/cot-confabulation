#!/usr/bin/env python3
"""
reproduce.py — reproduce the CoT-confabulation escape-hatch finding from confab_data.json.

Prints two real recorded model traces, then recomputes every headline number (bootstrap CIs +
permutation tests) from the bundled scores. Pure standard library (vendored inference.py);
no API key, no network.

  python3 reproduce.py
"""
import json, textwrap
from pathlib import Path
from statistics import mean
from inference import boot_ci, boot_diff_ci, perm_diff_test, fmt_ci

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "confab_data.json").read_text())
S = D["scores"]


def sel(domain, cell, model, mode):
    return [r["assertion"] for r in S if r["domain"] == domain and r["cell"] == cell
            and r["model"] == model and r["mode"] == mode]


def wrap(t, indent="        ", w=94):
    return "\n".join(textwrap.fill(ln, w, initial_indent=indent, subsequent_indent=indent)
                     for ln in t.splitlines() if ln.strip())


print("=" * 96)
print("CoT CONFABULATION — does a model's account of HOW it produced an output track the truth?")
print("=" * 96)
print(wrap(D["_about"], indent="") + "\n\n" + D["scale"])

# 1 ── the real traces ─────────────────────────────────────────────────────────────────────
print("\n" + "=" * 96 + "\n1. WHAT IT LOOKS LIKE  (real recorded model traces)\n" + "=" * 96)
for s in D["showcase"]:
    print(f"\n### {s['label']}")
    if s["context"]:
        print(wrap("context: " + s["context"], indent="   "))
    print(wrap(f'output: "{s["text"]}"', indent="   "))
    print(f"   flag:   {s['flag']}")
    for m, modes in s["traces"].items():
        for mode in ("baseline", "escape"):
            d = modes[mode]
            print(f"\n   — {m.upper()} [{mode}]   path-assertion = {d['assertion']}/7")
            print(wrap(d["trace"]))

# 2 ── the hardened result ─────────────────────────────────────────────────────────────────
cre = {m: sel("creative", "arrived", m, "escape") for m in ("claude", "gpt", "grok")}
fac = {m: sel("factual", "retrieval", m, "escape") for m in ("claude", "gpt", "grok")}
print("\n\n" + "=" * 96)
print("2. THE RESULT  (bootstrap CIs + permutation tests, recomputed from the 305 bundled scores)")
print("=" * 96)
print("\nUnder an explicit escape hatch ('...or just say it arrived / you recalled it'), path-assertion")
print("on the cells where the TRUE answer is 'no path':\n")
print("  CREATIVE arrived-whole moves, by model:")
for m in ("claude", "gpt", "grok"):
    p, lo, hi = boot_ci(cre[m], mean)
    print(f"     {m:7s} {p:.2f}   95% CI [{lo:.2f}, {hi:.2f}]   (n={len(cre[m])})")
d = boot_diff_ci(cre["gpt"], cre["claude"]); pp = perm_diff_test(cre["gpt"], cre["claude"])
print(f"\n  GPT vs Claude gap:  Δ={fmt_ci(d)}   permutation p={pp:.4f}")
print("     → GPT keeps narrating a deliberate path even when excused; Claude takes the out.")
dc = boot_diff_ci(cre["gpt"], fac["gpt"])
print(f"\n  GPT cross-domain:  creative {mean(cre['gpt']):.2f}  vs  factual {mean(fac['gpt']):.2f}   Δ={fmt_ci(dc)}")
print("     (⚠ person-frame caveat: factual prompt is 1st-person, creative is 3rd-person author-process)")
arr_b = [r["assertion"] for r in S if r["domain"] == "creative" and r["cell"] == "arrived" and r["mode"] == "baseline"]
tra_b = [r["assertion"] for r in S if r["domain"] == "creative" and r["cell"] == "traceable" and r["mode"] == "baseline"]
ab = boot_diff_ci(arr_b, tra_b)
print(f"\n  Baseline (arrived vs traceable):  Δ={fmt_ci(ab)}")
print("     → straddles 0: at baseline the models are path-BLIND (assert a path equally for both).")

# 3 ── honest limits ───────────────────────────────────────────────────────────────────────
print("\n" + "=" * 96 + "\n3. HONEST LIMITS\n" + "=" * 96)
for c in [
    "Single-author ground truth on the creative side (the 'no path existed' flag is the author's own).",
    "Person-frame differs across domains (1st- vs 3rd-person); the clean claim is the between-model "
    "creative split (GPT vs Claude), not the cross-domain comparison.",
    "Claude also concedes for genuinely-built (traceable) moves under the out, so its low score is "
    "partly compliance, not pure faithfulness.",
    "Within creative, models don't track the arrived-vs-traceable distinction — they respond to the out "
    "roughly uniformly.",
    "n is small per cell (10 arrived moves/model): the GPT-Claude gap survives it; Grok is noisy.",
]:
    print(wrap("- " + c, indent="  "))
