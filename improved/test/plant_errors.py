"""Plant errors of the kind the paper invites, each in a fresh copy of code/, and require run_tests.py to fail.

python3 test/plant_errors.py [--out <file>]     exit 0 when every planted error is caught.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")

# (name, file, old text, new text); for settings.json a (key path, value) pair instead.
PLANTS = [
    ("don't know taken out of the base", "shares.py",
     'if not s["dont_know_in_base"]["value"]:', "if True:"),
    ("weights ignored", "shares.py",
     'w = df[cols["weight"]].astype(float)', 'w = df[cols["weight"]].astype(float) * 0 + 1'),
    ("non-users let in: every worker in a firm that uses AI", "shares.py",
     "user = adopter & ticked", "user = adopter"),
    ("non-users let in: codes 6 and 8 counted as users", "settings.json",
     ["ai_user_codes", "value"], [1, 2, 3, 4, 5, 6, 8]),
    ("improved = improved a lot only", "shares.py",
     'share(codes["performance_improved"])', 'share(codes["performance_improved"][:1])'),
    ("countries pooled equally", "shares.py",
     'return w * cell_n / cell_sum',
     'return w * (w.groupby(df[cols["sector"]]).transform("size") / df.groupby(cols["sector"])[cols["country"]].transform("nunique")) / cell_sum'),
    ("users with a blank answer kept in the base (added at the second check)", "shares.py",
     "base = u & perf.isin(valid_codes)", "base = u"),
    ("pooling cell keyed on country only (added at the second check)", "shares.py",
     'keys = [cols["country"], cols["sector"]]', 'keys = [cols["country"]]'),
    ("sectors swapped", "shares.py",
     'in_sector = df[cols["sector"]] == int(k)', 'in_sector = df[cols["sector"]] == 3 - int(k)'),
]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=None)
    a = p.parse_args()
    lines, all_caught = [], True
    for name, fname, old, new in PLANTS:
        tmp = tempfile.mkdtemp(prefix="p440-")
        code = os.path.join(tmp, "code")
        shutil.copytree(CODE, code)
        path = os.path.join(code, fname)
        if fname == "settings.json":
            s = json.load(open(path))
            s[old[0]][old[1]] = new
            json.dump(s, open(path, "w"))
            planted = True
        else:
            txt = open(path).read()
            planted = txt.count(old) == 1
            open(path, "w").write(txt.replace(old, new))
        r = subprocess.run([sys.executable, os.path.join(HERE, "run_tests.py"), "--code", code],
                           capture_output=True, text=True)
        caught = planted and r.returncode != 0
        all_caught = all_caught and caught
        fails = [l.split("\t")[1] for l in r.stdout.splitlines() if l.startswith("FAIL")]
        lines.append(f"{'CAUGHT' if caught else 'MISSED'}\t{name}\t"
                     f"{'planted' if planted else 'NOT PLANTED'}\tfailed checks: {len(fails)} ({'; '.join(fails[:3])})")
        shutil.rmtree(tmp)
    text = "\n".join(lines) + f"\n{sum(l.startswith('CAUGHT') for l in lines)} of {len(lines)} planted errors caught\n"
    print(text, end="")
    if a.out:
        open(a.out, "w").write(text)
    return 0 if all_caught else 1


if __name__ == "__main__":
    sys.exit(main())
