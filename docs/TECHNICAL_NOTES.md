# Technical notes

The method and every assumption. The findings are in the [README](../README.md).

## Terms

- **Probability of default (PD):** the chance a member stops paying.
- **Loss given default (LGD):** the share of the balance lost if they do.
- **Expected credit loss (ECL):** PD × LGD × amount still owed. IFRS 9, the accounting rule for loans, asks lenders to set money aside for this.
- **Stage:** IFRS 9 sorts loans into three groups. Here stage 1 is up to 30 days late, stage 2 is 31 to 90 days late or restructured, and stage 3 is more than 90 days late.

## The loan book

`PortfolioGenerator` invents 2,000 loans with a fixed random seed (42), dated to 30 September 2026. They owe KES 231,864,700. There are five loan types, ten branches and nine sectors.

## Assumptions

All of these are mine, and so are the interest rates, loan terms, incomes and average days late in the generator. None comes from SACCO records, the Central Bank of Kenya or SASRA. The 10% minimum is also my own test level.

**Chance of default (PD)**

| Loan type | Stage 1 | Stage 2 | Stage 3 |
|---|---:|---:|---:|
| Emergency | 2.0% | 8.0% | 60% |
| Development | 1.2% | 5.0% | 50% |
| School fees | 1.8% | 7.0% | 55% |
| Business | 1.5% | 6.0% | 45% |
| Asset finance | 1.0% | 4.0% | 35% |

These are chances over the next year. A stage 3 loan is already more than 90 days late, which many lenders count as default, so here the figure means the chance that it is not brought back on track.

The chance is then multiplied by:

- 1 + 0.08 × the severity score below
- 1.3 if the loan is more than half of the member's yearly income, or 1.1 if more than 30%
- for farming loans, 1 + twice the fall in farm output, when it falls by more than 10%
- for trade and transport loans, 1 + the fall in the shilling, when it falls by more than 10%

It is capped at 99%.

**Share lost (LGD):** 65% with little or no collateral, 45% if collateral covers 30% to 80% of the balance, 25% above that. It is multiplied by 1 + 0.03 × severity and capped at 95%. I raise it for loans without collateral too, on the view that they are harder to collect in a bad economy. The table below shows the result without that.

**The three situations**

| Input | Normal year | Bad year | Very bad year | Points added to severity |
|---|---:|---:|---:|---|
| Economic growth | 5% | 2% | -1.5% | 2 per point below zero |
| Inflation | 6.5% | 10.5% | 14% | 1 per point above 5% |
| Central bank rate | 10% | 13% | 16% | 0.5 per point above 10% |
| Rise in unemployment | 0 | 3 points | 7 points | 1.5 per point |
| Fall in the shilling | 3% | 12% | 25% | 0.3 per point |
| Fall in farm output | 0 | 15% | 30% | 0.8 per point |
| **Severity score** | **2.4** | **27.1** | **57.0** | |
| Weight in the average | 60% | 30% | 10% | |

**Capital:** starts at 15% of loans. Capital left = 15% minus expected loss ÷ total loans.

## Changing one assumption at a time

Capital left, as a share of loans. The minimum is 10%.

| Change | Bad year | Very bad year |
|---|---:|---:|
| As built | 11.5% | 6.7% |
| Loans past their end date count as late | 9.9% | 4.9% |
| Chance of default is half as high | 13.2% | 10.8% |
| Chance of default is twice as high | 8.1% | -1.4% |
| Half as much is lost on each default | 13.3% | 10.8% |
| Share lost is doubled, up to 95% | 9.5% | 4.7% |
| Unsecured loans lose the same share every year | 11.8% | 7.2% |
| One in ten healthy loans gets worse | 10.7% | 4.8% |
| Each member's debts are added together | 11.2% | 6.0% |
| Starting capital is 12% | 8.5% | 3.7% |
| Starting capital is 18% | 14.5% | 9.7% |
| No drought | 13.0% | 10.7% |

- **Loans past their end date:** days late become at least the days since the loan should have ended.
- **Share lost, halved or doubled:** the change is applied after the 95% cap, and the result is capped again. That is why doubling the share lost does less than doubling the chance of default.
- **One in ten healthy loans gets worse:** a tenth of each stage 1 loan carries the stage 2 chance of default.
- **Each member's debts are added together:** income is compared with everything the member owes. Income is the average across that member's loans, because the invented records disagree.
- **No drought:** farm output does not fall, and everything else stays the same. Farm output adds 24 of the 57 severity points, so this result comes mostly from the weight I gave it, plus the extra effect a poor harvest has on farming loans.

## Problems I found in the loan book

- **649 loans have passed their end date and still owe money.** With them counted as late, the bad year ends 0.1 points under the minimum. I repeated that with 30 other invented books (seeds 0 to 29), and it fell below 10% in 22 and stayed above in 8, so it is a close call and not a firm result. My generator never lets a balance fall below 5% of the loan, and it sets days late without looking at the end date. I left it in, and show the effect.
- **One member number can have several names, counties and incomes.** The generator draws them again for every loan. The main result works loan by loan, so names and counties do not affect it.
- **16 loans owe more than was borrowed.** Noise in the generator does this. It could be unpaid interest in a real book.

## Losses by sector

In the bad year, farming loans have the highest loss rate (4.52%), followed by education (3.97%). The farming result is built in, because I assume a poor harvest makes farmers more likely to miss payments. The Excel report has all nine sectors.

## Other limits

- A real IFRS 9 calculation separates losses over 12 months from losses over the life of the loan, and discounts them. This one does neither.
- Interest income, running costs and existing provisions are left out.
- There is no history here, so I cannot test whether the predicted losses would have been right.
