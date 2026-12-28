"""Make up a worker survey file shaped as the paper describes it. Made-up data: they count for nothing.

python3 test/make_fake.py <folder>   writes <folder>/workers.csv and <folder>/margins.tsv

Shape taken from the paper (Lane, Williams and Broecke 2023):
- rows by country and sector: Table 2.1, p. 22 to 23 (number of observations, inputs as printed);
- AI users by sector: Figure 3.3 panel titles, p. 36 (n = 1,231 and 912);
- codes of Q001, Q007, Q013, Q018, Q019, Q032: Annex A.
The answers to Q032, the demographics and the weights are drawn at random and are not the paper's.
"""
import os
import sys

import numpy as np
import pandas as pd

# Table 2.1, number of observations (finance, manufacturing); Q001 codes.
TABLE_2_1 = {1: (326, 421), 2: (412, 425), 7: (393, 412), 3: (418, 428),
             4: (208, 234), 5: (402, 426), 6: (403, 426)}
USERS = {1: 1231, 2: 912}  # Figure 3.3 panel titles


def split(total, sizes):
    """Largest remainder: split total in proportion to sizes."""
    raw = np.array(sizes, float) * total / sum(sizes)
    out = np.floor(raw).astype(int)
    for i in np.argsort(-(raw - out))[: total - out.sum()]:
        out[i] += 1
    return out


def make(folder, seed=440):
    rng = np.random.default_rng(seed)
    parts = []
    for sector in (1, 2):
        countries = list(TABLE_2_1)
        sizes = [TABLE_2_1[c][sector - 1] for c in countries]
        users = split(USERS[sector], sizes)
        for c, n, nu in zip(countries, sizes, users):
            d = pd.DataFrame({"country": c, "sector": sector, "is_user": [1] * nu + [0] * (n - nu)})
            parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    n = len(df)
    # Non-users: some in adopting firms with "no interaction" or "don't know", the rest in firms without AI or not known.
    nonuser_kind = rng.choice(["adopter_none", "adopter_dk", "no", "dk"], size=n, p=[0.35, 0.05, 0.45, 0.15])
    df["adoption"] = np.where(df.is_user == 1, 1, np.select(
        [nonuser_kind == "adopter_none", nonuser_kind == "adopter_dk", nonuser_kind == "no"], [1, 1, 2], 8))
    for k in ["1", "2", "3", "4", "5", "6", "8"]:
        df["how_" + k] = np.where(df.adoption == 1, 0, np.nan)
    ways = rng.random((n, 5)) < np.array([0.6, 0.3, 0.1, 0.08, 0.25])
    ways[np.arange(n), rng.integers(0, 5, n)] = True  # every user ticks at least one way
    for j, k in enumerate(["1", "2", "3", "4", "5"]):
        df.loc[df.is_user == 1, "how_" + k] = ways[df.is_user == 1, j].astype(float)
    df.loc[(df.is_user == 0) & (nonuser_kind == "adopter_none") & (df.adoption == 1), "how_6"] = 1
    df.loc[(df.is_user == 0) & (nonuser_kind == "adopter_dk") & (df.adoption == 1), "how_8"] = 1
    df["aiuser"] = np.where(df.adoption == 1, np.where(df.is_user == 1, 1, 2), np.nan)
    perf = rng.choice([1, 2, 3, 4, 5, 8], size=n, p=[0.33, 0.40, 0.07, 0.02, 0.13, 0.05])
    df["impactperformanceuser"] = np.where(df.is_user == 1, perf, np.nan)
    df["employeeagecat2"] = rng.choice([1, 2, 3, 4, 5], size=n, p=[0.11, 0.25, 0.40, 0.21, 0.03])
    df["gender"] = rng.choice([1, 2, 3], size=n, p=[0.57, 0.425, 0.005])
    df["education"] = rng.choice([1, 2, 9], size=n, p=[0.52, 0.46, 0.02])
    df["weight"] = np.round(rng.lognormal(0, 0.45, n), 4)
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)  # order of completion
    df.insert(0, "respid", np.arange(100001, 100001 + n))
    df = df.drop(columns="is_user")
    os.makedirs(folder, exist_ok=True)
    df.to_csv(os.path.join(folder, "workers.csv"), index=False)
    # Made-up margins for the rake option: the same made-up shares in every country and sector.
    rows = []
    made_up = {"age": {1: .10, 2: .22, 3: .37, 4: .28, 5: .03},
               "gender": {1: .60, 2: .395, 3: .005},
               "education": {1: .35, 2: .635, 9: .015}}
    for c in TABLE_2_1:
        for k in (1, 2):
            for v, d in made_up.items():
                for cat, sh in d.items():
                    rows.append((c, k, v, cat, sh))
    pd.DataFrame(rows, columns=["country", "sector", "variable", "category", "share"]).to_csv(
        os.path.join(folder, "margins.tsv"), sep="\t", index=False)
    return df


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: make_fake.py <folder>")
    make(sys.argv[1])
