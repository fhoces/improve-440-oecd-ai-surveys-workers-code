"""One command: python3 code/run_all.py <inputs folder> [--out <folder>] [--settings <file>]

Reads the worker survey file named in settings.json from the inputs folder (and margins.tsv when
weight_mode is rake), and writes shares.tsv, choices.tsv and run.txt to the output folder
(default: out/ beside code/).
"""
import argparse
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shares as S  # noqa: E402


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser()
    p.add_argument("inputs")
    p.add_argument("--out", default=os.path.join(here, "..", "out"))
    p.add_argument("--settings", default=os.path.join(here, "settings.json"))
    a = p.parse_args(argv)
    try:
        s = S.load_settings(a.settings)
        if not os.path.isdir(a.inputs):
            raise S.Stop(f"inputs folder not found: {a.inputs}")
        df = S.load_workers(os.path.join(a.inputs, s["input_file"]))
        S.check_columns(df, s["columns"], s["weight_mode"]["value"], s["rake"]["variables"])
        margins = None
        if s["weight_mode"]["value"] == "rake":
            mp = os.path.join(a.inputs, s["rake"]["margins_file"])
            if not os.path.exists(mp):
                raise S.Stop("margins file not found: " + s["rake"]["margins_file"])
            margins = pd.read_csv(mp, sep="\t")
        table, report = S.shares(df, s, margins)
    except S.Stop as e:
        print("STOP:", e, file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    t = table.copy()
    for c in ["improved", "worsened", "no_effect", "dont_know"]:
        t[c + "_pct"] = t[c].map(S.pct)
    t.to_csv(os.path.join(a.out, "shares.tsv"), sep="\t", index=False, float_format="%.6f")
    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("choice\tvalue\tplace in the paper\n")
        for k in ["ai_user_codes", "dont_know_in_base", "weight_mode", "pooling", "blank_policy", "rounding"]:
            f.write(f"{k}\t{json.dumps(s[k]['value'])}\t{s[k]['place']}\n")
        f.write(f"improved\tcodes {s['codes']['performance_improved']}\tp. 35, 'either by a little or by a lot'; Q032 in Annex A\n")
        f.write(f"worsened\tcodes {s['codes']['performance_worsened']}\tQ032 in Annex A\n")
    with open(os.path.join(a.out, "run.txt"), "w") as f:
        f.write(f"rows read: {len(df)}\n")
        f.write("\n".join(report) + "\n")
    for _, r in t.iterrows():
        print(f"{r['sector']}: n AI users {r['n_ai_users']}, improved {r['improved']:.4f} ({r['improved_pct']}%), "
              f"worsened {r['worsened']:.4f} ({r['worsened_pct']}%), don't know {r['dont_know']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
