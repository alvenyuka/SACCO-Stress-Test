"""Every result in the README and the technical notes must match outputs/results.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))


def assert_says(file_name, phrases):
    text = " ".join((ROOT / file_name).read_text(encoding="utf-8").split())
    for phrase in phrases:
        assert phrase in text, f"{file_name} should say: {phrase}"


def what_if(change):
    for row in RESULTS["what_if"]:
        if row["change"] == change:
            return row


def test_readme():
    phrases = []
    for row in RESULTS["scenarios"].values():
        phrases.append(f"| {row['name']} | {row['total_ecl_kes']:,.0f} | {row['provision_rate']:.2%} | "
                       f"{row['capital_ratio_after_losses']:.1%} |")
    late = what_if("Loans past their end date count as late")
    past_end = RESULTS["loans_past_end_date"]
    assert past_end["median_days_late"] == 8  # "eight days late or less"
    books = RESULTS["other_books"]
    phrases += [
        f"{books['count']} other invented loan books, and {books['bad_year_below_minimum']} fell below the minimum",
        f"KES {RESULTS['scenarios']['severe']['capital_shortfall_to_minimum_kes'] / 1e6:.1f} million short",
        f"KES {RESULTS['probability_weighted']['total_ecl_kes'] / 1e6:.1f} million, or "
        f"{RESULTS['set_aside_if_past_end_counts_as_late_kes'] / 1e6:.1f} million if the loan dates",
        f"{past_end['count']} of the 2,000 loans",
        f"only {past_end['share_of_lending']:.0%} of the money",
        f"falls from {what_if('As built')['adverse']:.1%} to {late['adverse']:.1%}",
        f"rises from {what_if('As built')['severe']:.1%} to {what_if('Chance of default is half as high')['severe']:.1%}",
        f"only {what_if('Chance of default is twice as high')['adverse']:.1%} is left in the bad year",
        f"lifts the very bad year to {what_if('No drought')['severe']:.1%}",
    ]
    assert_says("README.md", phrases)
    # The README says halving either one gives the same 10.8%
    halved = [what_if("Chance of default is half as high")["severe"], what_if("Half as much is lost on each default")["severe"]]
    assert f"{halved[0]:.1%}" == f"{halved[1]:.1%}"


def test_technical_notes():
    phrases = []
    for row in RESULTS["what_if"]:
        phrases.append(f"| {row['change']} | {row['adverse']:.1%} | {row['severe']:.1%} |")
    books = RESULTS["other_books"]
    below = books["bad_year_below_minimum"]
    phrases.append(f"with {books['count']} other invented books (seeds 0 to 29), and it fell below 10% in {below} and "
                   f"stayed above in {books['count'] - below}")
    for name in ["Agriculture", "Education"]:
        phrases.append(f"{RESULTS['adverse_by_sector'][name]['provision_rate']:.2%}")
    assert_says("docs/TECHNICAL_NOTES.md", phrases)


def notebook_output():
    cells = json.loads((ROOT / "SACCO_Stress_Test.ipynb").read_text(encoding="utf-8"))["cells"]
    pieces = []
    for cell in cells:
        for output in cell.get("outputs", []):
            pieces.append("".join(output.get("text", [])))
            pieces.append("".join(output.get("data", {}).get("text/plain", [])))
    return " ".join("\n".join(pieces).split())


def test_readme_method():
    severity = []
    for name in ("base", "adverse", "severe"):
        severity.append(f"{RESULTS['scenarios'][name]['severity_score']:.1f}")
    assert_says("README.md", [
        f"{severity[0]} in a normal year, {severity[1]} in a bad one and {severity[2]} in a very bad one",
        "1,866 of the 2,000 are healthy",
        "1.43% × 26.8% × 82,200 = **KES 315**",
    ])
    printed = notebook_output()
    assert "1 1866 1318" in printed
    assert "Expected loss: 0.0143 x 0.268 x 82,200 = KES 315" in printed
