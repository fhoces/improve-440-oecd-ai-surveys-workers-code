# Improvement report: The impact of AI on the workplace (OECD AI surveys of employers and workers)

| | |
|---|---|
| Study | The impact of AI on the workplace: Main findings from the OECD AI surveys of employers and workers |
| Authors | Marguerita Lane, Morgan Williams and Stijn Broecke, 2023 |
| Version used | OECD Social, Employment and Migration Working Paper No. 288, published 27 March 2023, https://doi.org/10.1787/ea0a0fe1-en |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code for the chain to the main result, written from the paper; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.10 dollars at API list prices: 2.29 for the searches, the code and its checks and 1.81 for the second check and this repository |

## 1. Summary
The main result is that 79% of AI users in finance and 80% in manufacturing say AI improved their own job performance, against 8% in both sectors who say it worsened it (Figure 3.3, p. 36). The authors published no code, and the survey answers are given only to accredited researchers on application. This repository adds Python code that goes from the worker answers, shaped as the questionnaire in Annex A describes them, to these shares by sector, with every open choice as a named switch. The code has been tested on made-up files only, so it gives no number of the study.

## 2. What the authors published
The working paper, with the full worker and employer questionnaires (Annexes A and B), the sample counts by country (Tables 2.1 and 2.2) and error tolerance tables (Annex D). The paper refers to a technical report on sampling, data cleaning and weighting; it was not found. Searched on 28 December 2026: GitHub (repositories and code, including the questionnaire's variable names: one unrelated student project that uses the published figures, no answers of respondents); DataCite (nothing); a web search (the OECD project page, which says the 2022 microdata are open to accredited researchers for non-commercial research through an application form); the OECD project page itself (it refuses automated requests); the list of all 1,576 datasets of the OECD Data Explorer (none from these surveys). The same project page is reported to offer a spreadsheet of the figures' values. Such a table repeats the published results and does not change the score.

## 3. What was improved
`code/` holds the chain. It reads the worker file (CSV or Stata), marks AI users, builds the weights, pools the seven countries within each sector, and writes the shares who say AI improved, worsened or did not change their performance, and the share who do not know, by sector, unrounded and in whole percents. An AI user is a worker whose company uses AI (question Q013) and who ticks one of five ways of interacting with AI (Q018 codes 1 to 5), as in footnote 7 (p. 32) and the rule of Q019 (p. 105). When the file holds the survey's own user flag (Q019), the code checks that it agrees, row by row, and stops if not. Improved means "improved it a lot" or "a little" (p. 35); worsened means "worsened it a little" or "a lot" (Q032, p. 111).

`code/settings.json` holds every choice and the names of the columns. The real file's names are not known; they are mapped there.

`test/` holds a file of 11 made-up workers with results computed by hand, a generator of a made-up file of 5,334 workers with the counts of Table 2.1 and the AI-user counts of Figure 3.3, the tests and the planted errors.

## 4. How it was checked
- The hand-computed file: the code gives the hand results to six decimals in both sectors (12 checks).
- The made-up file of 5,334 workers: 1,231 and 912 AI users, as built. After the pooling step, each country's weighted share of its sector equals the weighted column of Table 2.1 (p. 22 to 23) to one decimal, in all 14 cells. This checks the reading that each country keeps its sample share.
- The optional raking reaches its made-up margins within 0.000001.
- The run stops with a clear message on a missing file, a missing column and a user flag that differs from Q019.
- Nine errors of the kind the paper invites were planted, one at a time, in a copy of the code: "don't know" out of the base, weights ignored, all workers of AI-using firms counted as users, codes 6 and 8 counted as users, "improved" as "a lot" only, countries pooled equally, sectors swapped, AI users with a blank answer kept in the base, and the pooling done by country without the sector. The checks failed for each of the nine.
- A run from a clean copy gave identical files.
- A second check by a separate agent wrote its own code from the paper, before reading this code, and ran it on the same made-up file: the same shares to six decimals in both sectors (72.5466% and 72.4864% improved, 8.6793% and 9.8522% worsened), and the same under the options for pooling, weights and "don't know". It planted three errors of its own. Two were caught. The third, AI users with a blank answer kept in the base, was not, because no test file held such a worker. A test with one such worker was added; it now fails under that error. The main output did not move.
All 37 checks pass.

## 5. What it does not do
It has never run on the survey answers, so it does not reproduce 79%, 80% or 8%. It does not rebuild the weights: the paper names the variables (age, gender and education, matched to official statistics, p. 22) but the targets and the procedure are in the technical report that was not found. A raking option is included and works on made-up targets only. It does not compute the significance tests (z-tests with a Kish adjustment, p. 23). It covers the performance question only, not the other four bars of Figure 3.3, nor the employer survey.

## 6. Choices the paper does not state
- Who counts as an AI user: Q018 codes 1 to 5 (default, footnote 7); option code 1 only.
- "Don't know" in the denominator: kept (default), because the bars of Figure 3.3 include a "Don't know" segment and the panel n counts all AI users.
- Weights: the file's weight column (default); options unweighted, or raking on age, gender and education to targets supplied in a margins file. In raking, a target category with no respondent in a country and sector is dropped and the other targets rescaled.
- Pooling of countries: weights rescaled so that each country and sector sums to its number of respondents, as Table 2.1 implies (default); option each country an equal share.
- A blank answer among AI users: counted, reported and left out of the base (default); option stop.
- Rounding: whole percents, half up.
Details: `code/settings.json` and `out/choices.tsv`.

## 7. How to get the data
The OECD holds the 2022 microdata of the worker and employer surveys. Access is limited to accredited researchers who show a need for non-commercial research, through an application form on the OECD project page of the AI surveys of employers and workers. Nothing was requested or obtained in this improvement. The repository holds no data. Once the file is at hand, map its column names in `code/settings.json`. The first check on the real file is the number of AI users: 1,231 in finance and 912 in manufacturing (Figure 3.3).

## 8. How to run it
Python 3.11 with pandas 2.2 and numpy 1.26. From the folder `improved/`:
- `python3 code/run_all.py <inputs folder>`: the folder holds the worker file (name in settings) and, for raking, `margins.tsv`. Results go to `out/`.
- `python3 test/run_tests.py`: the checks of section 4.
- `python3 test/plant_errors.py`: the planted errors.
- `python3 test/make_fake.py <folder>` writes the made-up input folder (the same bytes at each run, seed 440); then `python3 code/run_all.py <folder>` gives the shares of the made-up file in `out/`.

## 9. Files
- `improved/code/`: `run_all.py`, `shares.py`, `settings.json`.
- `improved/inputs/SOURCES.tsv`: the one input, the worker survey file, and where access is asked for.
- `improved/test/`: `tiny.csv` and `tiny-expected.tsv` (made up, by hand), `make_fake.py`, `run_tests.py`, `plant_errors.py`.
- `improved/out/`: `checks.txt`, `planted.txt`, `choices.tsv`, and the shares of the made-up file (`shares.tsv`, `run.txt`), which are not results of the study.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 3 of 6, does not change.
