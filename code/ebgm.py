"""Gamma-Poisson Shrinker (DuMouchel 1999) and BCPNN information component
(Norén, Hopstadius and Bate 2013, Stat Methods Med Res 22:57-69).

Given a contingency table of counts n_ij (item i x event j) this fits the two-component gamma
mixture prior on the relative reporting ratio lambda_ij = n_ij / E_ij by maximizing the marginal
(negative-binomial mixture) likelihood over all cells, then returns for each cell the posterior
geometric mean EBGM = exp(E[log lambda]) and the 5th / 95th posterior percentiles EB05 / EB95.
"""
import numpy as np
import pandas as pd
from scipy import optimize, special, stats


def expected_counts(table: pd.DataFrame) -> pd.DataFrame:
    """E_ij = n_i. * n_.j / n_.. under independence of item and event."""
    n = table.values.astype(float)
    row, col, tot = n.sum(1, keepdims=True), n.sum(0, keepdims=True), n.sum()
    return pd.DataFrame(row @ col / tot, index=table.index, columns=table.columns)


def _nb_logpmf(n, a, b, E):
    # lambda ~ Gamma(a, rate b)  =>  n | E ~ NegBin(size=a, p = b/(b+E))
    p = b / (b + E)
    return stats.nbinom.logpmf(n, a, p)


def _neg_loglik(theta, n, E):
    a1, b1, a2, b2 = np.exp(theta[:4])
    P = special.expit(theta[4])
    l1 = _nb_logpmf(n, a1, b1, E) + np.log(P)
    l2 = _nb_logpmf(n, a2, b2, E) + np.log1p(-P)
    return -np.sum(np.logaddexp(l1, l2))


def fit_prior(n, E):
    """Maximize the marginal likelihood over all cells with E > 0, from four starting points. Returns the hyperparameters.

    Each log hyperparameter is bounded to [-8, 10]; a fitted value at a bound is reported as is.
    """
    n = np.asarray(n, float).ravel(); E = np.asarray(E, float).ravel()
    keep = E > 0
    n, E = n[keep], E[keep]
    starts = [(0.2, 0.1, 2.0, 4.0, 1 / 3), (0.5, 0.5, 2.0, 2.0, 0.5), (0.1, 0.1, 1.0, 1.0, 0.2),
              (1.0, 1.0, 0.3, 0.1, 0.5)]
    best = None
    for a1, b1, a2, b2, P in starts:
        x0 = np.array([np.log(a1), np.log(b1), np.log(a2), np.log(b2), special.logit(P)])
        res = optimize.minimize(_neg_loglik, x0, args=(n, E), method="L-BFGS-B",
                                bounds=[(-8, 10)] * 4 + [(-8, 8)])
        if best is None or res.fun < best.fun:
            best = res
    a1, b1, a2, b2 = np.exp(best.x[:4]); P = float(special.expit(best.x[4]))
    return {"alpha1": a1, "beta1": b1, "alpha2": a2, "beta2": b2, "P": P, "nll": float(best.fun), "cells": int(n.size)}


def posterior(n, E, prior):
    """Per-cell posterior: mixture weight Q on component 1, EBGM, EB05, EB95."""
    n = np.asarray(n, float); E = np.asarray(E, float)
    a1, b1, a2, b2, P = (prior[k] for k in ("alpha1", "beta1", "alpha2", "beta2", "P"))
    l1 = _nb_logpmf(n, a1, b1, E) + np.log(P)
    l2 = _nb_logpmf(n, a2, b2, E) + np.log1p(-P)
    Q = np.exp(l1 - np.logaddexp(l1, l2))
    A1, B1, A2, B2 = a1 + n, b1 + E, a2 + n, b2 + E
    elog = Q * (special.digamma(A1) - np.log(B1)) + (1 - Q) * (special.digamma(A2) - np.log(B2))
    ebgm = np.exp(elog)

    def quantile(q):
        out = np.empty_like(ebgm)
        flat = zip(Q.ravel(), A1.ravel(), B1.ravel(), A2.ravel(), B2.ravel())
        for k, (qq, aa1, bb1, aa2, bb2) in enumerate(flat):
            cdf = lambda x: qq * stats.gamma.cdf(x, aa1, scale=1 / bb1) + (1 - qq) * stats.gamma.cdf(x, aa2, scale=1 / bb2) - q
            hi = max(stats.gamma.ppf(0.999, aa1, scale=1 / bb1), stats.gamma.ppf(0.999, aa2, scale=1 / bb2), 1e-6)
            out.ravel()[k] = optimize.brentq(cdf, 0.0, hi * 2)
        return out

    return {"Q": Q, "EBGM": ebgm, "EB05": quantile(0.05), "EB95": quantile(0.95)}


def ic(n, E):
    """BCPNN information component with shrinkage 0.5 (Norén et al. 2013) and its 2.5% lower bound."""
    n = np.asarray(n, float); E = np.asarray(E, float)
    ic_ = np.log2((n + 0.5) / (E + 0.5))
    lo = np.log2(stats.gamma.ppf(0.025, n + 0.5, scale=1 / (E + 0.5)))
    return {"IC": ic_, "IC025": lo}


def run(table: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Long-format results for every cell of an item x event count table.

    Q1 is the posterior weight on mixture component 1. The two components are unordered, so Q1 is not comparable
    across tables.
    """
    E = expected_counts(table)
    prior = fit_prior(table.values, E.values)
    post = posterior(table.values, E.values, prior)
    icv = ic(table.values, E.values)
    rows = []
    for i, item in enumerate(table.index):
        for j, ev in enumerate(table.columns):
            rows.append({"item": item, "event": ev, "n": int(table.iat[i, j]), "E": float(E.iat[i, j]),
                         "RR": float(table.iat[i, j] / E.iat[i, j]) if E.iat[i, j] > 0 else np.nan,
                         "EBGM": float(post["EBGM"][i, j]), "EB05": float(post["EB05"][i, j]),
                         "EB95": float(post["EB95"][i, j]), "Q1": float(post["Q"][i, j]),
                         "IC": float(icv["IC"][i, j]), "IC025": float(icv["IC025"][i, j])})
    return pd.DataFrame(rows), prior


if __name__ == "__main__":
    # Simulated table with two planted signals and one tiny item: check signal recovery and shrinkage.
    rng = np.random.default_rng(1)
    rows, cols = 15, 12
    base_r = rng.gamma(2, 400, rows); base_c = rng.dirichlet(np.ones(cols))
    mix = rng.random((rows, cols)) < 0.85
    lam = np.where(mix, rng.gamma(20, 1 / 20, (rows, cols)), rng.gamma(3, 1 / 1.2, (rows, cols)))
    lam[3, 5] = 4.0; lam[10, 2] = 3.0
    E0 = np.outer(base_r, base_c)
    N = rng.poisson(E0 * lam)
    N[12, :] = rng.poisson(E0[12, :] * 0.02)   # tiny item
    N[12, 7] = 2                               # chance count in the tiny item
    tab = pd.DataFrame(N, index=[f"i{k}" for k in range(rows)], columns=[f"e{k}" for k in range(cols)])
    res, prior = run(tab)
    print("prior", {k: round(v, 3) if isinstance(v, float) else v for k, v in prior.items()})
    top = res.sort_values("EB05", ascending=False).head(4)
    print(top[["item", "event", "n", "E", "RR", "EBGM", "EB05", "IC025"]].round(2).to_string(index=False))
    tiny = res[(res.item == "i12") & (res.event == "e7")]
    print(tiny[["n", "E", "RR", "EBGM", "EB05"]].round(2).to_string(index=False))
    cells = res.set_index(["item", "event"])
    assert (cells.loc[[("i3", "e5"), ("i10", "e2")], "EB05"] > 1).all(), "planted signal not detected"
    assert tiny.EBGM.iloc[0] < tiny.RR.iloc[0] / 2, "tiny cell not shrunk"
    print("ok")
