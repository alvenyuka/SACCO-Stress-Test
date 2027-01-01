"""Print the results and write the Excel report.

Run: python report.py
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from stress_test_engine import (MIN_CAPITAL_RATIO, REPORT_DATE, SCENARIOS, PortfolioGenerator, StressTestEngine,
                                capital_ratio)
from what_if import run_what_ifs

OUTPUT_PATH = "outputs/sacco_stress_test_report.xlsx"
MONEY, PERCENT, DECIMAL, TEXT = "#,##0", "0.00%", "0.0", "General"

INPUTS = [
    ("Economic growth (%)", "gdp_growth"),
    ("Inflation (%)", "inflation"),
    ("Central bank rate (%)", "cbr_rate"),
    ("Rise in unemployment (points)", "unemployment_change"),
    ("Fall in the shilling (%)", "kes_depreciation"),
    ("Change in farm output (%)", "agricultural_shock"),
]


def print_report(results):
    base = results["base"]["portfolio"]
    print(f"{base['total_loans']:,} loans, KES {base['total_outstanding']:,.0f} still owed\n")
    print(f"{'Situation':<18}{'Expected loss (KES)':>20}{'% of loans':>12}{'Capital left':>14}")
    for key, scenario in SCENARIOS.items():
        row = results[key]["portfolio"]
        left = capital_ratio(row["total_ecl"], row["total_outstanding"])
        warning = "  below the minimum" if left < MIN_CAPITAL_RATIO else ""
        print(f"{scenario.name:<18}{row['total_ecl']:>20,.0f}{row['aggregate_provision_rate']:>12.2%}{left:>14.1%}{warning}")
    weighted = results["weighted_ecl"]
    print(f"{'Weighted average':<18}{weighted['total_ecl']:>20,.0f}{weighted['provision_rate']:>12.2%}")


def write_table(sheet, row, headers, rows, formats):
    """Write a table starting at the given row and return the first free row below it."""
    for column, header in enumerate(headers, 1):
        cell = sheet.cell(row=row, column=column, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for values in rows:
        row += 1
        for column, value in enumerate(values, 1):
            cell = sheet.cell(row=row, column=column, value=value)
            cell.number_format = formats[column - 1]
    return row + 2


def add_title(sheet, row, text):
    sheet.cell(row=row, column=1, value=text).font = Font(bold=True, size=13, color="1F4E79")
    return row + 1


def set_widths(sheet, first, others, columns):
    sheet.column_dimensions["A"].width = first
    for letter in columns:
        sheet.column_dimensions[letter].width = others


def write_summary(sheet, results):
    row = add_title(sheet, 1, "SACCO stress test: summary")
    sheet.cell(row=row, column=1, value=f"Invented loan book as at {REPORT_DATE:%d %B %Y}. Not a real SACCO.")
    rows = []
    for key, scenario in SCENARIOS.items():
        result = results[key]["portfolio"]
        left = capital_ratio(result["total_ecl"], result["total_outstanding"])
        rows.append([scenario.name, scenario.probability, result["total_ecl"], result["aggregate_provision_rate"], left])
    weighted = results["weighted_ecl"]
    rows.append(["Weighted average", None, weighted["total_ecl"], weighted["provision_rate"], None])
    headers = ["Situation", "Weight", "Expected loss (KES)", "Share of loans", "Capital left"]
    row = write_table(sheet, row + 2, headers, rows, [TEXT, "0%", MONEY, PERCENT, PERCENT])

    row = add_title(sheet, row, "What each situation assumes")
    rows = []
    for label, key in INPUTS:
        values = [label]
        for name in SCENARIOS:
            values.append(results[name]["portfolio"]["macro_params"][key])
        rows.append(values)
    write_table(sheet, row, ["Input"] + [scenario.name for scenario in SCENARIOS.values()], rows,
                [TEXT, DECIMAL, DECIMAL, DECIMAL])
    set_widths(sheet, 32, 20, "BCDE")


def write_stages(sheet, results):
    row = 1
    headers = ["Stage", "Loans", "Still owed (KES)", "Expected loss (KES)", "Share of loans", "Average PD", "Average LGD"]
    for key, scenario in SCENARIOS.items():
        row = add_title(sheet, row, scenario.name)
        rows = []
        for stage, data in results[key]["stages"].items():
            rows.append([stage, data["count"], data["outstanding"], data["ecl"], data["provision_rate"], data["avg_pd"],
                         data["avg_lgd"]])
        row = write_table(sheet, row, headers, rows, [TEXT, MONEY, MONEY, MONEY, PERCENT, PERCENT, PERCENT])
    set_widths(sheet, 18, 20, "BCDEFG")


def write_sectors(sheet, results):
    row = add_title(sheet, 1, "Expected loss by sector in the bad year")
    rows = []
    for sector, data in results["adverse"]["sectors"].items():
        rows.append([sector, data["count"], data["outstanding"], data["ecl"], data["provision_rate"]])
    headers = ["Sector", "Loans", "Still owed (KES)", "Expected loss (KES)", "Share of loans"]
    write_table(sheet, row, headers, rows, [TEXT, MONEY, MONEY, MONEY, PERCENT])
    set_widths(sheet, 18, 20, "BCDE")


def write_what_ifs(sheet, rows):
    row = add_title(sheet, 1, "Capital left if one assumption changes")
    table = [[item["change"], item["adverse"], item["severe"]] for item in rows]
    write_table(sheet, row, ["Change", "Bad year", "Very bad year"], table, [TEXT, PERCENT, PERCENT])
    set_widths(sheet, 42, 16, "BC")


def write_excel(results, what_ifs, path):
    workbook = Workbook()
    workbook.properties.creator = "Alven Yuka"
    write_summary(workbook.active, results)
    workbook.active.title = "Summary"
    write_stages(workbook.create_sheet("Loan stages"), results)
    write_sectors(workbook.create_sheet("Sectors"), results)
    write_what_ifs(workbook.create_sheet("What if"), what_ifs)
    workbook.save(path)


if __name__ == "__main__":
    loans = PortfolioGenerator(seed=42).generate(2000)
    stress_results = StressTestEngine(loans).run_all_scenarios()
    print_report(stress_results)
    os.makedirs("outputs", exist_ok=True)
    write_excel(stress_results, run_what_ifs(loans), OUTPUT_PATH)
    print(f"\nSaved {OUTPUT_PATH}")
