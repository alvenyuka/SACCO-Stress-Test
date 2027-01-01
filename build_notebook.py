"""Write SACCO_Stress_Test.ipynb. Edit this file, not the notebook, then run:

    python build_notebook.py
    python -m jupyter nbconvert --to notebook --execute --inplace SACCO_Stress_Test.ipynb
"""
import nbformat as nbf

NOTEBOOK = "SACCO_Stress_Test.ipynb"
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


md("""
# Would a savings co-operative survive a very bad year?

A SACCO lends its members' savings to other members. I work out how much it could lose if the economy turned bad, and how much of its own
money (its capital) would be left. The 2,000 loans are invented, and so are the three situations.

**Result:** capital ends at 11.5% of loans in a bad year and 6.7% in a very bad one, against a 10% minimum. But a problem with the loan
dates takes the bad year down to 9.9%, right at the minimum.

## 1. Inspect the loan book
""")
code("""
import json
from dataclasses import asdict

import matplotlib.pyplot as plt
import pandas as pd

from stress_test_engine import (EQUITY_SHARE, MIN_CAPITAL_RATIO, SCENARIOS, PortfolioGenerator,
                                StressTestEngine, capital_ratio)
from what_if import count_past_end_date_as_late, run_what_ifs

pd.options.display.float_format = "{:,.2f}".format

loans = PortfolioGenerator(seed=42).generate(2000)
book = pd.DataFrame([asdict(loan) for loan in loans])
book[["loan_id", "member_id", "member_name", "product", "principal", "outstanding", "term_months", "dpd",
      "disbursement_date"]].head()
""")
code("""
print("Missing values:", book.isna().sum().sum())
print("Repeated loan numbers:", book["loan_id"].duplicated().sum())
print(f"Total still owed: KES {book['outstanding'].sum():,.0f}")
book[["principal", "outstanding", "term_months", "dpd", "monthly_income"]].describe().loc[["min", "50%", "max"]]
""")
md("""
Nothing is missing or repeated. `dpd` is days past due, so half of the loans are at most a week late. Next I check whether the columns
agree with each other.
""")
code("""
members = book.groupby("member_id")
several = members.size() > 1
print("Members with more than one loan:", several.sum())
print("  of those, with more than one name:", (members["member_name"].nunique() > 1).sum())

print("  of those, with more than one county:", (members["county"].nunique() > 1).sum())

print("\\nLoans that owe more than was borrowed:", (book["outstanding"] > book["principal"]).sum())

book["days_past_end"] = [loan.days_past_end for loan in loans]
ended = book[book["days_past_end"] > 0]
print("\\nLoans past their end date that still owe money:", len(ended))
print(f"  share of all money owed: {ended['outstanding'].sum() / book['outstanding'].sum():.1%}")
print(f"  middle value, days since the end date: {ended['days_past_end'].median():.0f}")
print(f"  middle value, days late on record: {ended['dpd'].median():.0f}")
""")
md("""
Two problems:

- **The same member number has different names and counties.** Neither can be trusted, so I drop both and work loan by loan.
- **649 loans should already be fully repaid, yet half of them are recorded as eight days late or less.** Either the days late are wrong, or some members were given more time.

## 2. Clean it

I invented the loans, so I know where the fault is: my generator sets the days late without looking at the end date. With a real SACCO I would
have to ask. So I keep the records as they are for the main result, and make a second version where those loans count as late from
their end date.
""")
code("""
book = book.drop(columns=["member_name", "county"])
corrected_loans = count_past_end_date_as_late(loans)

book["stage"] = [loan.ifrs9_stage for loan in loans]
book["stage, corrected"] = [loan.ifrs9_stage for loan in corrected_loans]
pd.DataFrame({
    "As recorded": book["stage"].value_counts(),
    "End dates counted": book["stage, corrected"].value_counts(),
}).sort_index()
""")
md("""
The accounting rule for loans (IFRS 9) sorts them into three stages. Stage 1 is healthy, stage 2 is more than 30 days late, and stage 3 is more
than 90 days late. Counting the end dates moves hundreds of loans from stage 1 to stage 3.

## 3. Work out the loss on one loan

Expected loss = chance the member stops paying × share lost if they do × amount still owed. Here is one loan by hand, in a normal year.
""")
code("""
loan = loans[0]
normal = SCENARIOS["base"]
engine = StressTestEngine(loans)
print(f"{loan.product} loan, stage {loan.ifrs9_stage}, KES {loan.outstanding:,.0f} owed, collateral KES {loan.collateral_value:,.0f}")
print(f"One loan is {loan.loan_to_income:.0%} of the member's yearly income")

result = engine.stress_one_loan(loan, normal)
print(f"\\nChance of default: {result['pd']:.2%}")
print(f"Share lost: {result['lgd']:.1%}")
print(f"Expected loss: {result['pd']:.4f} x {result['lgd']:.3f} x {loan.outstanding:,.0f} = KES {result['ecl']:,.0f}")
""")
md("""
The chance of default starts from a table I set by hand, for each stage and loan type. A worse economy raises it, and so does owing a lot compared
with income. The share lost depends on collateral, something the SACCO can sell.

## 4. Test the whole book

Each situation gets a severity score built from growth, inflation, interest rates, jobs, the shilling and farm output.
""")
code("""
results = engine.run_all_scenarios()
rows = []
for key, scenario in SCENARIOS.items():
    totals = results[key]["portfolio"]
    rows.append({
        "Situation": scenario.name,
        "Severity": scenario.severity_score,
        "Expected loss (KES)": totals["total_ecl"],
        "Share of loans lost, %": totals["aggregate_provision_rate"] * 100,
        "Capital left, %": capital_ratio(totals["total_ecl"], totals["total_outstanding"]) * 100,
    })
pd.DataFrame(rows).set_index("Situation")
""")
md("""
I assume capital starts at 15% of loans and test against a 10% minimum, a level I chose myself. **The SACCO passes the bad year and fails the very bad one.**

IFRS 9 asks for one figure to set aside, so I average the three by how likely I think they are: 60%, 30% and 10%.
""")
code("""
print(f"Amount to set aside: KES {results['weighted_ecl']['total_ecl']:,.0f}")
room = (EQUITY_SHARE - MIN_CAPITAL_RATIO) * book["outstanding"].sum()
print(f"Loss that would take capital down to 10%: KES {room:,.0f}")
""")
md("""
## 5. Count the loans past their end date

Now the same test on the second version of the book.
""")
code("""
corrected = StressTestEngine(corrected_loans).run_all_scenarios()
rows = []
for key, scenario in SCENARIOS.items():
    row = {"Situation": scenario.name}
    for label, version in [("As recorded", results), ("End dates counted", corrected)]:
        totals = version[key]["portfolio"]
        row[label] = capital_ratio(totals["total_ecl"], totals["total_outstanding"]) * 100
    rows.append(row)
print("Capital left, %")
pd.DataFrame(rows).set_index("Situation")
""")
md("""
**The bad year loses its cushion and lands right at the minimum.** These loans hold only 3% of the money, but I treat a loan more than 90 days late as far more
likely to be lost.

## 6. Change one assumption at a time

My numbers are guesses. So I change one assumption, keep the rest, and see whether the answer holds.
""")
code("""
changes = pd.DataFrame(run_what_ifs(loans)).set_index("change") * 100
changes.columns = ["Bad year, %", "Very bad year, %"]
changes
""")
code("""
ordered = changes.sort_values("Very bad year, %")
ax = ordered.plot.barh(figsize=(8, 5), color=["#5b8db0", "#b3541e"], width=0.75)
ax.axvline(MIN_CAPITAL_RATIO * 100, color="black", linestyle="--", linewidth=1)
ax.set_title("Capital left, % of loans (dashed line: 10% minimum)", loc="left")
ax.set_ylabel("")
ax.spines[["top", "right"]].set_visible(False)
plt.show()
""")
md("""
The chance of default and the share lost matter most. Halve either one and the SACCO passes even the very bad year. Double either one (the share lost can't go
above 95%) and it fails the bad year too.

The drought matters as well, but mostly because I gave farm output a large weight in the severity score.

## 7. What I would tell the board

- On these records, the SACCO copes with a bad year but not a very bad one.
- Check the loan dates first. They use up the bad year's cushion.
- Then measure from past loans how often members default and how much you recover. Doubling my guess for defaults leaves no capital at all in the very bad year.

**Limits**

- The loans are invented and the assumptions are mine, so this shows how the test works, not the health of any SACCO.
- Healthy loans stay healthy in the main result. If one in ten got worse, capital in the very bad year would fall to 4.8%.
- Interest income and running costs are left out.
- There is no history here to check the predicted losses against.
""")
code("""
# The notebook must agree with the file the README numbers come from
with open("outputs/results.json", encoding="utf-8") as file:
    saved = json.load(file)
for key in SCENARIOS:
    assert saved["scenarios"][key]["total_ecl_kes"] == round(results[key]["portfolio"]["total_ecl"], 2)
assert saved["what_if"] == run_what_ifs(loans)
print("The notebook and the saved results agree")
""")

notebook = nbf.v4.new_notebook(cells=cells)
notebook.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
for number, cell in enumerate(notebook.cells):
    cell["id"] = f"cell-{number:02d}"
nbf.write(notebook, NOTEBOOK)
print(f"wrote {NOTEBOOK} with {len(cells)} cells")
