# Improvement of "The impact of AI on the workplace: Main findings from the OECD AI surveys of employers and workers" (Lane, Williams and Broecke)

OECD Social, Employment and Migration Working Paper No. 288, March 2023.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from the answers of the worker survey to the shares of AI users who say AI improved or worsened their own job
performance, by sector. It has been tested on made-up files only and has never run on the survey answers. Everything is in `improved/`. It holds
none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1787/ea0a0fe1-en. The worker questionnaire, which gives the names and codes of the variables, is its Annex A.
  The authors published no code. Section 2 of the report lists the places searched.
- **The 2022 OECD worker survey on the impact of AI on the workplace (microdata)**: not public. The OECD gives it to accredited researchers for
  non-commercial research, on application through the project page of the OECD AI surveys of employers and workers
  (https://www.oecd.org/en/about/projects/aisurveysofemployersandworkers.html).
- **The technical report on sampling and weighting**, cited by the paper: not found.

## Running

Python 3 with pandas and numpy. From `improved/`:

    python3 test/run_tests.py              # checks on made-up files
    python3 test/plant_errors.py           # each planted error must make the checks fail
    python3 test/make_fake.py fake         # a made-up input folder of 5,334 workers
    python3 code/run_all.py fake           # shares of the made-up file, in out/

With the survey file: map its column names in `code/settings.json`, put it in a folder and run `python3 code/run_all.py <folder>`.
