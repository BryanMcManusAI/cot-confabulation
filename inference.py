#!/usr/bin/env python3
"""
inference.py — shared, dependency-free statistical inference for the judge-auditor
program. Pure stdlib (no scipy/numpy) so it runs anywhere the rest of the repo does.

Gives every headline number an interval and a test:
  - wilson_ci          95% CI for a proportion (accuracy vs chance)
  - binom_two_sided    exact two-sided binomial p-value
  - boot_ci            percentile bootstrap CI for any statistic of one sample
  - boot_diff_ci       bootstrap CI for a difference of group means (the tier "gap")
  - perm_diff_test     label-permutation two-sided p for a difference of means
  - cluster_boot_prop  pair-CLUSTERED bootstrap CI for pairwise accuracy
                       (the honest interval when both A/B orders of one item-pair
                       are not independent observations)
  - mcnemar_exact      exact McNemar (binomial on discordant pairs)
  - spearman + boot CI via boot_ci with the spearman helper

Convention: 95% intervals, two-sided tests, deterministic (seeded) bootstraps.
"""
import math
import random
from collections import defaultdict

Z95 = 1.959963984540054
DEFAULT_B = 10000


# ----------------------------------------------------------------- proportions
def wilson_ci(k, n, z=Z95):
    """Wilson score interval for k successes in n trials. Robust near 0/1 and small n."""
    if n == 0:
        return (float("nan"), float("nan"))
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n))
    return (max(0.0, center - half), min(1.0, center + half))


def _binom_pmf(k, n, p):
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def binom_two_sided(k, n, p=0.5):
    """Exact two-sided binomial test (method of small p-values)."""
    if n == 0:
        return 1.0
    pk = _binom_pmf(k, n, p)
    tol = pk * (1 + 1e-7)
    return min(1.0, sum(_binom_pmf(i, n, p) for i in range(n + 1) if _binom_pmf(i, n, p) <= tol))


# ----------------------------------------------------------------- bootstraps
def _percentiles(vals, ci=0.95):
    vals = sorted(v for v in vals if v == v)  # drop nan
    if not vals:
        return (float("nan"), float("nan"))
    lo_i = int((1 - ci) / 2 * len(vals))
    hi_i = int((1 + ci) / 2 * len(vals)) - 1
    lo_i = max(0, min(lo_i, len(vals) - 1))
    hi_i = max(0, min(hi_i, len(vals) - 1))
    return (vals[lo_i], vals[hi_i])


def boot_ci(data, statfn, B=DEFAULT_B, ci=0.95, seed=0):
    """Percentile bootstrap CI of statfn over a resample of `data` (a list)."""
    data = list(data)
    n = len(data)
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    point = statfn(data)
    rng = random.Random(seed)
    reps = []
    for _ in range(B):
        sample = [data[rng.randrange(n)] for _ in range(n)]
        try:
            reps.append(statfn(sample))
        except Exception:  # noqa: BLE001
            pass
    lo, hi = _percentiles(reps, ci)
    return (point, lo, hi)


def boot_diff_ci(a, b, B=DEFAULT_B, ci=0.95, seed=0):
    """Bootstrap CI for mean(a) - mean(b), resampling each group independently."""
    a, b = list(a), list(b)
    if not a or not b:
        return (float("nan"), float("nan"), float("nan"))
    point = sum(a) / len(a) - sum(b) / len(b)
    rng = random.Random(seed)
    reps = []
    na, nb = len(a), len(b)
    for _ in range(B):
        sa = sum(a[rng.randrange(na)] for _ in range(na)) / na
        sb = sum(b[rng.randrange(nb)] for _ in range(nb)) / nb
        reps.append(sa - sb)
    lo, hi = _percentiles(reps, ci)
    return (point, lo, hi)


def perm_diff_test(a, b, B=20000, seed=0):
    """Two-sided permutation p-value for mean(a) - mean(b) (exchangeable labels)."""
    a, b = list(a), list(b)
    if not a or not b:
        return float("nan")
    obs = abs(sum(a) / len(a) - sum(b) / len(b))
    pool = a + b
    na = len(a)
    rng = random.Random(seed)
    hits = 0
    for _ in range(B):
        rng.shuffle(pool)
        d = abs(sum(pool[:na]) / na - sum(pool[na:]) / len(pool[na:]))
        if d >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (B + 1)


def cluster_boot_prop(decisions, B=DEFAULT_B, ci=0.95, seed=0):
    """
    Pair-clustered bootstrap CI for a proportion. `decisions` is a list of
    (cluster_id, value in {0,1}); resampling is over CLUSTERS (item-pairs), so the
    two order-presentations of one pair count as one dependent unit, not two.
    Returns (point_acc, lo, hi, n_clusters, n_decisions).
    """
    by = defaultdict(list)
    for cid, v in decisions:
        by[cid].append(v)
    clusters = list(by.values())
    n_dec = sum(len(c) for c in clusters)
    if not clusters:
        return (float("nan"), float("nan"), float("nan"), 0, 0)
    point = sum(sum(c) for c in clusters) / n_dec
    rng = random.Random(seed)
    m = len(clusters)
    reps = []
    for _ in range(B):
        num = den = 0
        for _ in range(m):
            c = clusters[rng.randrange(m)]
            num += sum(c)
            den += len(c)
        reps.append(num / den)
    lo, hi = _percentiles(reps, ci)
    return (point, lo, hi, m, n_dec)


# ----------------------------------------------------------------- paired/2x2
def mcnemar_exact(b, c):
    """Exact McNemar p-value on discordant counts b, c (binomial vs 0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    return binom_two_sided(min(b, c), n, 0.5)


def two_prop_diff_ci(k1, n1, k2, n2, B=DEFAULT_B, ci=0.95, seed=0):
    """Bootstrap CI for p1 - p2 (independent binomials) — e.g. rubric vs bare accuracy."""
    a = [1] * k1 + [0] * (n1 - k1)
    b = [1] * k2 + [0] * (n2 - k2)
    return boot_diff_ci(a, b, B=B, ci=ci, seed=seed)


# ----------------------------------------------------------------- correlation
def _ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def _pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs) ** 0.5
    dy = sum((y - my) ** 2 for y in ys) ** 0.5
    return num / (dx * dy) if dx and dy else float("nan")


def spearman(pairs):
    """pairs = list of (x, y). Spearman rho."""
    if len(pairs) < 2:
        return float("nan")
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    return _pearson(_ranks(xs), _ranks(ys))


def fmt_ci(t):
    """Pretty (point [lo, hi]) for a 3-tuple."""
    p, lo, hi = t[0], t[1], t[2]
    return f"{p:+.3f} [{lo:+.3f}, {hi:+.3f}]"


if __name__ == "__main__":
    # self-test against known values
    lo, hi = wilson_ci(48 * 0.40, 48)  # ~0.40 acc at n=48
    print(f"Wilson 0.40@48 -> [{lo:.3f}, {hi:.3f}]  (should straddle 0.50: {lo <= 0.5 <= hi})")
    print(f"binom two-sided k=19,n=48 -> p={binom_two_sided(19, 48):.3f}")
    print(f"perm test identical groups -> p~1: {perm_diff_test([1,2,3],[1,2,3],B=2000):.2f}")
