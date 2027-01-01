# Would a savings co-operative survive a very bad year?

A SACCO lends its members' savings to other members. If a drought hits and many stop paying, everyone who saved is exposed. I built a stress test in Python that works out the loss and how much of the SACCO's own money (its capital) would be left.

On an invented book of 2,000 loans, **it copes with a bad year but not a very bad one**. Then I checked the loan dates, and the bad year's pass came down to almost exactly the minimum.

[![tests](https://github.com/alvenyuka/SACCO-Stress-Test/actions/workflows/ci.yml/badge.svg)](https://github.com/alvenyuka/SACCO-Stress-Test/actions/workflows/ci.yml)

![Two bar charts. Expected losses are KES 1.8 million in a normal year, 8.1 million in a bad year and 19.3 million in a very bad year. Capital left is 14.2%, 11.5% and 6.7% of loans, against a 10% minimum](figures/ecl_and_capital_by_scenario.png)

## What I found

| Situation | Expected loss (KES) | Share of loans lost | Capital left |
|---|---:|---:|---:|
| Normal year | 1,813,103 | 0.78% | 14.2% |
| Bad year | 8,081,952 | 3.49% | 11.5% |
| Very bad year | 19,270,186 | 8.31% | 6.7% |

- **A very bad year breaks it.** I assume capital starts at 15% of loans, and I set the 10% minimum myself. It ends KES 7.7 million short.
- **The amount to set aside today** is an average of the three, with more weight on the likelier ones. My simplified estimate is KES 5.4 million, or 8.1 million if the loan dates below are right.

## The records that changed the answer

Before trusting the result, I inspected the loan book. 649 of the 2,000 loans had passed their end date and still owed money, yet half of them were recorded as eight days late or less.

They hold only 3% of the money, so they are easy to miss. But if they count as late from their end date, capital in the bad year falls from 11.5% to 9.9%. **The cushion is gone.** It lands right at the 10% minimum, so I would not call it a clear pass or a clear fail. I repeated this with 30 other invented loan books, and 22 fell below the minimum.

I invented these loans, so the fault is in my own generator. In a real SACCO, some of these loans may have been given more time, which would explain the gap. I would ask before running any stress test.

## Which assumption matters most?

I set the assumptions by hand, so I changed them one at a time.

![Chart of capital left in the bad and very bad year when one assumption changes. Doubling the chance of default does the most damage, leaving 8.1% in the bad year and less than nothing in the very bad year. Halving it, or halving the share lost, keeps the very bad year above the minimum](figures/what_if.png)

Of the assumptions about losses, the two that matter most are how many members stop paying and how much is lost when they do. If I halve either one, capital in the very bad year rises from 6.7% to 10.8% and the SACCO passes. If I double the chance of default, only 8.1% is left in the bad year, and nothing in the very bad one.

Taking out the drought also lifts the very bad year to 10.7%, mostly because of the weight I gave farm output.

**What I would tell a board:** check the loan dates, then measure how often your own members default and how much you recover. My guesses for those decide the answer.

## How it works

For each loan: **chance the member stops paying × share lost if they do × amount still owed.**

1. **Sort the loans by how late they are.** Up to 30 days is healthy, 31 to 90 is a warning, and more than 90 is serious. On the records as they stand, 1,866 of the 2,000 are healthy.
2. **Give each loan a chance of default.** I set these by hand for each loan type. They run from 1.0% for a healthy asset loan to 60% for an emergency loan that is seriously late. Owing a lot compared with income raises it.
3. **Set the share lost.** It is 25% when there is plenty to sell (collateral), 45% when there is some, and 65% when there is little or nothing.
4. **Score the economy.** Growth, prices, interest rates, jobs, the shilling and farm output give one severity score: 2.4 in a normal year, 27.1 in a bad one and 57.0 in a very bad one. A higher score raises both the chance of default and the share lost. Farming loans are hit harder when the harvest fails, and trade and transport loans when the shilling falls sharply.
5. **Add up the losses** and take them off the capital.

Here is one loan in a normal year. The member owes KES 82,200 and has good collateral, so the expected loss is 1.43% × 26.8% × 82,200 = **KES 315**.

The [notebook](https://nbviewer.org/github/alvenyuka/SACCO-Stress-Test/blob/main/SACCO_Stress_Test.ipynb) goes through it step by step, and the [Excel report](outputs/sacco_stress_test_report.xlsx) has the tables.

## Choices I made

- **I invented the loans instead of using a real lender's records.** Real ones are private. The same loans come out on every run, so anyone can check the results.
- **The three situations are my own, not official ones.** They do not come from the Central Bank of Kenya or SASRA, the SACCO regulator.
- **I report the date problem beside the main result rather than quietly fixing it.** Either the dates or the days late could be wrong, and only the SACCO could say which.

## Limits

- The loans are invented and the chances of default are my guesses. This shows how the test works, not the health of any SACCO.
- A healthy loan stays in the healthy group even in a very bad year. If one in ten got worse, capital would drop to 4.8%.
- The minimum is a simple check against total loans, not the full legal calculation.
- I count only losses. The interest the SACCO earns in the year, its running costs and anything already set aside are left out.
- The amount to set aside covers one year. The accounting rule asks for losses over the whole life of a loan once it is late, so the real figure would be higher.

## How to run it

```bash
pip install -r requirements.txt
python report.py          # prints the results and writes the Excel report
python make_figures.py    # writes outputs/results.json and the charts
python -m pytest          # runs the tests
```

`stress_test_engine.py` holds the loan book and the loss calculation, and `what_if.py` the changed assumptions. The [technical notes](docs/TECHNICAL_NOTES.md) list every assumption.

## License

MIT, see [LICENSE](LICENSE).

Alven Yuka · [LinkedIn](https://www.linkedin.com/in/alven-yuka-610b78174/) · [Email](mailto:alvenyuka2@gmail.com)
