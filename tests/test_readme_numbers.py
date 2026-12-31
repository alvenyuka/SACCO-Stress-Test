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
    phrases += [
        f"KES {RESULTS['scenarios']['severe']['capital_shortfall_to_minimum_kes'] / 1e6:.1f} million short",
        f"set aside KES {RESULTS['probability_weighted']['total_ecl_kes'] / 1e6:.1f} million",
        f"{past_end['count']} of the 2,000 loans",
        f"only {past_end['share_of_lending']:.0%} of the money",
        f"falls from {what_if('As built')['adverse']:.1%} to {late['adverse']:.1%}",
        f"rises from 6.7% to {what_if('Chance of default is half as high')['severe']:.1%}",
        f"{what_if('Chance of default is twice as high')['adverse']:.1%} in the bad year",
    ]
    assert_says("README.md", phrases)


def test_technical_notes():
    phrases = []
    for row in RESULTS["what_if"]:
        phrases.append(f"| {row['change']} | {row['adverse']:.1%} | {row['severe']:.1%} |")
    for name in ["Agriculture", "Education"]:
        phrases.append(f"{RESULTS['adverse_by_sector'][name]['provision_rate']:.2%}")
    assert_says("docs/TECHNICAL_NOTES.md", phrases)
