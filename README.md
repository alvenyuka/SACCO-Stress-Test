# SACCO Stress Test

This Python tool estimates how much a Kenyan SACCO (a savings and credit co-operative owned by its members) could lose on its loans if the economy turned bad, and whether it would have enough capital left. Capital is the SACCO's own money, its cushion against losses. The tool runs on 2,000 made-up loans.

[![tests](https://github.com/alvenyuka/SACCO-Stress-Test/actions/workflows/ci.yml/badge.svg)](https://github.com/alvenyuka/SACCO-Stress-Test/actions/workflows/ci.yml)

![Two bar charts: expected loan losses rise from the base case to the severe case, and the capital left falls below the 10% minimum in the severe case](figures/ecl_and_capital_by_scenario.png)

## The problem

A SACCO lends out its own members' savings. If a drought hits and many members stop paying, the loss falls on everyone who saved.

Accounting rules (IFRS 9) ask lenders to set money aside for loans before they go bad. A stress test shows the board how much that is in a normal year and in a very bad one.

**The loans are invented.** The results show how the tool works, not the health of any real SACCO.

## What I found

| Situation (name in the charts) | Expected loss (KES) | Share of all loans | Capital left, as a share of loans |
|---|---:|---:|---:|
| Normal year (base) | 1,813,103 | 0.78% | 14.2% |
| Bad year (adverse) | 8,081,952 | 3.49% | 11.5% |
| Very bad year (severely adverse) | 19,270,186 | 8.31% | 6.7% |

**1. How bad can it get?** In the very bad year, with drought, high prices and a weak shilling together, losses are about ten times those of a normal year.

**2. Would the SACCO still have enough capital?** Not in the very bad year. Capital drops to 6.7%, below the 10% minimum I chose to test against. It would be KES 7,676,951 short.

**3. How much should it set aside today?** KES 5,439,466. This averages the three situations, with more weight on the likelier ones (60%, 30% and 10%).

**4. Which loans lose the most?** In shillings, education loans: KES 1,198,332 in the bad year. As a share of what was lent, farming loans: 4.52%, because I assumed a poor harvest makes farmers more likely to miss payments.

![Bar chart of loss rate by sector in the bad year, with agriculture the highest at 4.52%](figures/sector_provision_adverse.png)

## How it works

The loans are made up, so there was no messy data to clean. With a real loan book, inspecting and cleaning it would be the first and longest step.

For each loan, the tool multiplies three things:

**chance the member stops paying × share of the money lost if they do × amount still owed**

1. The program creates the 2,000 loans and sorts them into healthy, worrying and already in trouble.
2. Each loan gets a chance of default and a share that would be lost. Loans backed by collateral, something the lender can sell, lose less.
3. A worse economy (growth, inflation, interest rates, jobs, the shilling, farm output) pushes both up.
4. The losses are added up, written to an Excel report and taken off the SACCO's capital.

## Choices I made

- **I made up the loans instead of using a real lender's records.** The same loans are created on every run, so anyone can repeat the results.
- **The three situations are my own and not official ones.** They do not come from the Central Bank of Kenya or SASRA, the SACCO regulator.
- **Losses depend on collateral rather than one flat rate.** A loan backed by property loses less than one backed by nothing.

## Limits

- The chances of default and the severity of each situation are my assumptions, not taken from past SACCO records.
- A healthy loan stays in the healthy group even in the very bad year. In practice some would move to a worse group, so the worst loss is probably too low.
- I assumed the SACCO starts with capital equal to 15% of its loans.

## How to run it

```bash
pip install -r requirements.txt
PYTHONIOENCODING=utf-8 python stress_test_engine.py   # prints the results and writes the Excel report
python make_figures.py                                 # draws the charts
```

In PowerShell, run `$env:PYTHONIOENCODING='utf-8'` first, then `python stress_test_engine.py`.

## Where things are

The loss calculation is in `stress_test_engine.py`, and the capital test and charts are in `make_figures.py`. The Excel report is in `outputs/`. For the IFRS 9 detail (stages, PD, LGD, ECL), see the [technical notes](docs/TECHNICAL_NOTES.md).

## License

MIT, see [LICENSE](LICENSE).

Alven Yuka · [LinkedIn](https://www.linkedin.com/in/alven-yuka-610b78174/) · [Email](mailto:alvenyuka2@gmail.com)
