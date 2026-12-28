"""Tests of the build. python3 test/run_tests.py [--code <code folder>] [--checks <file>]

Exit 0 when every check passes, 1 otherwise. Writes each check with its pair of numbers.
All data used here are made up (tiny.csv by hand, the large file by make_fake.py), except the
counts and weighted shares of Table 2.1 (p. 22 to 23), typed below as printed, to test the pooling step.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))

# Table 2.1, % of total (weighted), finance and manufacturing, by Q001 country code.
TABLE_2_1_WEIGHTED = {1: (12.7, 15.2), 2: (16.1, 15.3), 7: (15.3, 14.9), 3: (16.3, 15.4),
                      4: (8.1, 8.4), 5: (15.7, 15.4), 6: (15.7, 15.4)}


def load_module(code):
    spec = importlib.util.spec_from_file_location("shares_under_test", os.path.join(code, "shares.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--code", default=os.path.join(HERE, "..", "code"))
    p.add_argument("--checks", default=None)
    a = p.parse_args()
    S = load_module(a.code)
    settings = S.load_settings(os.path.join(a.code, "settings.json"))
    lines, ok = [], True

    def check(name, got, want, passed):
        nonlocal ok
        ok = ok and passed
        lines.append(f"{'PASS' if passed else 'FAIL'}\t{name}\tours {got}\ttarget {want}")

    # 1. Hand-computed tiny file.
    tiny = pd.read_csv(os.path.join(HERE, "tiny.csv"))
    exp = pd.read_csv(os.path.join(HERE, "tiny-expected.tsv"), sep="\t")
    try:
        t, _ = S.shares(tiny, settings)
        for _, e in exp.iterrows():
            r = t[t.sector == e.sector]
            if r.empty:
                check(f"tiny {e.sector}: sector present", "absent", "present", False)
                continue
            r = r.iloc[0]
            check(f"tiny {e.sector}: n AI users", r.n_ai_users, e.n_ai_users, r.n_ai_users == e.n_ai_users)
            check(f"tiny {e.sector}: blank answers among users", r.n_blank_dropped, 0, r.n_blank_dropped == 0)
            for c in ["improved", "worsened", "no_effect", "dont_know"]:
                check(f"tiny {e.sector}: {c}", f"{r[c]:.6f}", f"{e[c]:.6f}", abs(r[c] - e[c]) < 5e-7)
    except S.Stop as err:
        check("tiny file runs", f"stop: {err}", "runs", False)

    # 1b. An AI user with a blank answer (added at the second check): dropped, counted, shares unchanged.
    # Its weight 1.25 keeps the cell factor at 5 / 6.25 = 4 / 5, as in tiny-expected.tsv.
    try:
        tb = pd.concat([tiny, tiny[tiny.respid == 1].assign(respid=99, impactperformanceuser=float("nan"), weight=1.25)],
                       ignore_index=True)
        t2, _ = S.shares(tb, settings)
        r = t2[t2.sector == "Finance and insurance"].iloc[0]
        e = exp[exp.sector == "Finance and insurance"].iloc[0]
        check("tiny + blank user: blank answers dropped", r.n_blank_dropped, 1, r.n_blank_dropped == 1)
        check("tiny + blank user: improved unchanged", f"{r.improved:.6f}", f"{e.improved:.6f}",
              abs(r.improved - e.improved) < 5e-7)
    except S.Stop as err:
        check("tiny + blank user runs", f"stop: {err}", "runs", False)

    # 2. Rounding half up.
    check("rounding 0.785", S.pct(0.785), 79, S.pct(0.785) == 79)
    check("rounding 0.7849", S.pct(0.7849), 78, S.pct(0.7849) == 78)

    # 3. Made-up file of 5,334 rows: user counts and pooling against Table 2.1.
    sys.path.insert(0, HERE)
    import make_fake
    tmp = tempfile.mkdtemp(prefix="t440-")
    fake = make_fake.make(tmp)
    check("fake file rows (Table 2.1 total)", len(fake), 5334, len(fake) == 5334)
    try:
        t, _ = S.shares(fake, settings)
        for k, name in settings["codes"]["sector"].items():
            want = make_fake.USERS[int(k)]
            got = int(t[t.sector == name].n_ai_users.iloc[0]) if (t.sector == name).any() else -1
            check(f"fake {name}: n AI users", got, want, got == want)
        w = S.make_weights(fake, settings)
        for c, pair in TABLE_2_1_WEIGHTED.items():
            for k in (1, 2):
                sect = fake.sector == k
                got = round(100 * w[sect & (fake.country == c)].sum() / w[sect].sum(), 1)
                check(f"pooling: weighted share of country {c} in sector {k}", got, pair[k - 1],
                      abs(got - pair[k - 1]) < 0.051)
    except S.Stop as err:
        check("fake file runs", f"stop: {err}", "runs", False)

    # 4. The rake option reaches its (made-up) margins.
    s2 = json.loads(json.dumps(settings))
    s2["weight_mode"]["value"] = "rake"
    margins = pd.read_csv(os.path.join(tmp, "margins.tsv"), sep="\t")
    w = S.rake(fake, pd.Series(1.0, index=fake.index), s2, margins)
    worst = 0.0
    for (c, k), g in fake.groupby(["country", "sector"]):
        for v in s2["rake"]["variables"]:
            col = s2["columns"][v]
            have = w[g.index].groupby(g[col]).sum() / w[g.index].sum()
            m = margins[(margins.country == c) & (margins.sector == k) & (margins.variable == v)]
            m = m[m.category.isin(have.index)]  # empty categories rescaled away, as the code does
            for _, mr in m.iterrows():
                worst = max(worst, abs(have.get(mr.category, 0) - mr.share / m.share.sum()))
    check("rake: largest gap to margins", f"{worst:.2e}", "< 1e-6", worst < 1e-6)

    # 5. Clear stops.
    run_all = os.path.join(a.code, "run_all.py")

    def stops(inputs, label):
        r = subprocess.run([sys.executable, "-I", run_all, inputs, "--out", os.path.join(tmp, "o")],
                           capture_output=True, text=True)
        check(f"stop on {label}", f"exit {r.returncode}: {r.stderr.strip()[:80]}", "exit 2 with STOP",
              r.returncode == 2 and "STOP" in r.stderr)

    empty = os.path.join(tmp, "empty")
    os.makedirs(empty)
    stops(empty, "missing input file")
    nocol = os.path.join(tmp, "nocol")
    os.makedirs(nocol)
    tiny.drop(columns="weight").to_csv(os.path.join(nocol, "workers.csv"), index=False)
    stops(nocol, "missing weight column")
    bad = os.path.join(tmp, "badflag")
    os.makedirs(bad)
    b = tiny.copy()
    b.loc[b.respid == 3, "aiuser"] = 1
    b.to_csv(os.path.join(bad, "workers.csv"), index=False)
    stops(bad, "user flag that differs from aiuser")

    shutil.rmtree(tmp)
    text = "\n".join(lines) + f"\n{sum(l.startswith('PASS') for l in lines)} of {len(lines)} checks passed\n"
    print(text, end="")
    if a.checks:
        with open(a.checks, "w") as f:
            f.write(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
