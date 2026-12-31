"""Change one assumption at a time and see how much capital is left."""
from dataclasses import replace

from stress_test_engine import (LTI_HIGH, LTI_HIGH_MULTIPLIER, LTI_MEDIUM, LTI_MEDIUM_MULTIPLIER, MAX_PD, SCENARIOS,
                                StressTestEngine, capital_ratio)

SHARE_THAT_WORSENS = 0.10  # healthy loans that move to the next stage


def count_past_end_date_as_late(loans):
    """A loan past its end date is late by at least the days since that date."""
    corrected = []
    for loan in loans:
        corrected.append(replace(loan, dpd=max(loan.dpd, loan.days_past_end)))
    return corrected


class MemberDebtEngine(StressTestEngine):
    """Compare income with everything the member owes, not with one loan at a time."""

    def __init__(self, loans):
        super().__init__(loans)
        self.debts = {}
        self.incomes = {}
        for loan in self.active:
            self.debts[loan.member_id] = self.debts.get(loan.member_id, 0) + loan.outstanding
            self.incomes.setdefault(loan.member_id, []).append(loan.monthly_income)

    def _lti_multiplier(self, loan):
        incomes = self.incomes[loan.member_id]
        yearly_income = 12 * sum(incomes) / len(incomes)
        ratio = self.debts[loan.member_id] / yearly_income
        if ratio > LTI_HIGH:
            return LTI_HIGH_MULTIPLIER
        if ratio > LTI_MEDIUM:
            return LTI_MEDIUM_MULTIPLIER
        return 1.0


class WorseningEngine(StressTestEngine):
    """Let a tenth of the healthy loans carry the higher chance of default of the next stage."""

    def _get_pd(self, loan, scenario):
        chance = super()._get_pd(loan, scenario)
        if loan.ifrs9_stage != 1:
            return chance
        step_up = self.STAGE_PD[2][loan.product] / self.STAGE_PD[1][loan.product]
        worse = min(chance * step_up, MAX_PD)
        return (1 - SHARE_THAT_WORSENS) * chance + SHARE_THAT_WORSENS * worse


def capital_left(engine, scenario, equity_share=0.15):
    result = engine.run_scenario(scenario)["portfolio"]
    return capital_ratio(result["total_ecl"], result["total_outstanding"], equity_share)


def run_what_ifs(loans):
    """Capital left in the bad and very bad year, one row for each change."""
    as_built = StressTestEngine(loans)
    cases = [
        ("As built", as_built, 0.15),
        ("Loans past their end date count as late", StressTestEngine(count_past_end_date_as_late(loans)), 0.15),
        ("Chance of default is half as high", StressTestEngine(loans, pd_factor=0.5), 0.15),
        ("Chance of default is twice as high", StressTestEngine(loans, pd_factor=2), 0.15),
        ("Half as much is lost on each default", StressTestEngine(loans, lgd_factor=0.5), 0.15),
        ("One in ten healthy loans gets worse", WorseningEngine(loans), 0.15),
        ("Each member's debts are added together", MemberDebtEngine(loans), 0.15),
        ("Starting capital is 12%", as_built, 0.12),
        ("Starting capital is 18%", as_built, 0.18),
    ]
    rows = []
    for name, engine, equity_share in cases:
        rows.append({
            "change": name,
            "adverse": capital_left(engine, SCENARIOS["adverse"], equity_share),
            "severe": capital_left(engine, SCENARIOS["severe"], equity_share),
        })
    no_drought = replace(SCENARIOS["severe"], agricultural_shock=0.0)
    rows.append({
        "change": "No drought",
        "adverse": capital_left(as_built, replace(SCENARIOS["adverse"], agricultural_shock=0.0)),
        "severe": capital_left(as_built, no_drought),
    })
    return rows
