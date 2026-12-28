"""Shares of AI users who say AI improved or worsened their own job performance, by sector.

Built from the description in Lane, Williams and Broecke (2023), OECD SEM Working Paper 288,
chapter 2 (survey method, Table 2.1), chapter 3 (Figure 3.3) and Annex A (worker questionnaire).
Every open choice is read from settings.json. No number of the paper is in this file.
"""
import json
import os
import sys

import numpy as np
import pandas as pd


class Stop(Exception):
    """A clear stop: a missing input, a missing column or a check that failed."""


def load_settings(path):
    with open(path) as f:
        return json.load(f)


def load_workers(path):
    if not os.path.exists(path):
        raise Stop(f"input file not found: {os.path.basename(path)}")
    if path.lower().endswith(".dta"):
        return pd.read_stata(path, convert_categoricals=False)
    return pd.read_csv(path)


def check_columns(df, cols, weight_mode, rake_vars):
    need = [cols["country"], cols["sector"], cols["adoption"], cols["performance"]]
    need += list(cols["how"].values())
    if weight_mode == "file":
        need.append(cols["weight"])
    if weight_mode == "rake":
        need += [cols[v] for v in rake_vars]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise Stop("columns missing from the input file: " + ", ".join(missing))


def flag_users(df, s):
    """AI user: the company uses AI (Q013 = yes) and Q018 holds one of the user codes."""
    cols, codes = s["columns"], s["codes"]
    adopter = df[cols["adoption"]] == codes["adoption_yes"]
    user_cols = [cols["how"][str(c)] for c in s["ai_user_codes"]["value"]]
    ticked = (df[user_cols].fillna(0) == 1).any(axis=1)
    user = adopter & ticked
    # The file's own derived flag (Q019), when present and the paper's definition is in use.
    if cols.get("aiuser") in df.columns and s["ai_user_codes"]["value"] == [1, 2, 3, 4, 5]:
        theirs = df[cols["aiuser"]] == codes["aiuser_yes"]
        diff = int((theirs != user).sum())
        if diff:
            raise Stop(f"user flag differs from the file's aiuser column in {diff} rows")
    return user


def rake(df, base, s, margins):
    """Iterative proportional fitting within each country and sector cell."""
    cols, r = s["columns"], s["rake"]
    w = base.astype(float).copy()
    for (c, k), idx in df.groupby([cols["country"], cols["sector"]]).groups.items():
        m = margins[(margins["country"] == c) & (margins["sector"] == k)]
        if m.empty:
            raise Stop(f"no margins for country {c}, sector {k}")
        sub = df.loc[idx]
        for _ in range(r["iterations"]):
            worst = 0.0
            for v in r["variables"]:
                mv = m[m["variable"] == v]
                target = dict(zip(mv["category"], mv["share"]))
                cats = sub[cols[v]].unique()
                absent = [x for x in cats if x not in target]
                if absent:
                    raise Stop(f"category {absent} of {v} has no margin (country {c}, sector {k})")
                # A margin category with no respondent in the cell cannot be met: the targets of the
                # categories present are rescaled to sum to one (settings: rake.empty_category).
                present = sum(target[x] for x in cats)
                target = {x: target[x] / present for x in cats}
                tot = w[idx].sum()
                for cat in cats:
                    sel = idx[(sub[cols[v]] == cat).to_numpy()]
                    have = w[sel].sum() / tot
                    want = target[cat]
                    worst = max(worst, abs(have - want))
                    w[sel] *= want / have
            if worst < r["tolerance"]:
                break
    return w


def make_weights(df, s, margins=None):
    cols = s["columns"]
    mode = s["weight_mode"]["value"]
    if mode == "file":
        w = df[cols["weight"]].astype(float)
        if w.isna().any() or (w <= 0).any():
            raise Stop("weights missing or not positive")
    elif mode == "none":
        w = pd.Series(1.0, index=df.index)
    elif mode == "rake":
        if margins is None:
            raise Stop("weight_mode rake needs the margins file")
        w = rake(df, pd.Series(1.0, index=df.index), s, margins)
    else:
        raise Stop(f"unknown weight_mode {mode}")
    # Pooling of the seven countries within a sector.
    keys = [cols["country"], cols["sector"]]
    cell_sum = w.groupby([df[k] for k in keys]).transform("sum")
    cell_n = w.groupby([df[k] for k in keys]).transform("size")
    pooling = s["pooling"]["value"]
    if pooling == "sample_size":
        return w * cell_n / cell_sum
    if pooling == "equal":
        sector_n = w.groupby(df[cols["sector"]]).transform("size")
        n_countries = df.groupby(cols["sector"])[cols["country"]].transform("nunique")
        return w * (sector_n / n_countries) / cell_sum
    raise Stop(f"unknown pooling {pooling}")


def shares(df, s, margins=None):
    cols, codes = s["columns"], s["codes"]
    user = flag_users(df, s)
    w = make_weights(df, s, margins)
    perf = df[cols["performance"]]
    valid_codes = (codes["performance_improved"] + codes["performance_worsened"]
                   + codes["performance_no_effect"] + codes["performance_dont_know"])
    rows, report = [], []
    for k, name in codes["sector"].items():
        in_sector = df[cols["sector"]] == int(k)
        u = in_sector & user
        blank = u & ~perf.isin(valid_codes)
        if int(blank.sum()) and s["blank_policy"]["value"] == "stop":
            raise Stop(f"{int(blank.sum())} AI users in sector {k} with a blank or unknown answer")
        base = u & perf.isin(valid_codes)
        if not s["dont_know_in_base"]["value"]:
            base = base & ~perf.isin(codes["performance_dont_know"])
        wb = w[base].sum()
        if wb == 0:
            raise Stop(f"no AI users with an answer in sector {k}")

        def share(group):
            return float(w[base & perf.isin(group)].sum() / wb)

        out = {
            "sector": name,
            "n_ai_users": int(u.sum()),
            "n_base": int(base.sum()),
            "n_blank_dropped": int(blank.sum()),
            "improved": share(codes["performance_improved"]),
            "worsened": share(codes["performance_worsened"]),
            "no_effect": share(codes["performance_no_effect"]),
            "dont_know": share(codes["performance_dont_know"]),
        }
        for c in valid_codes:
            out[f"code_{c}"] = share([c])
        rows.append(out)
        report.append(f"sector {name}: {int(u.sum())} AI users, {int(blank.sum())} blank answers dropped")
    return pd.DataFrame(rows), report


def pct(x):
    """Whole percent, half up."""
    return int(np.floor(100 * x + 0.5))


if __name__ == "__main__":
    sys.exit("run code/run_all.py <inputs folder>")
