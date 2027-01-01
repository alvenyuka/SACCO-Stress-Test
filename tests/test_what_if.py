"""Tests for the changed assumptions."""
from dataclasses import replace
from datetime import timedelta

import pytest

from stress_test_engine import REPORT_DATE, SCENARIOS, Loan, StressTestEngine
from what_if import MemberDebtEngine, SteadyUnsecuredEngine, WorseningEngine, count_past_end_date_as_late


@pytest.fixture
def loan():
    return Loan(loan_id="L1", member_id="M1", member_name="A", branch="Thika", product="Business", principal=100_000,
                outstanding=50_000, rate=0.14, term_months=12, dpd=5, status="Active",
                disbursement_date=REPORT_DATE - timedelta(days=100), collateral_value=0, monthly_income=10_000)


def loss(engine):
    return engine.run_scenario(SCENARIOS["base"])["portfolio"]["total_ecl"]


def test_loan_loss_by_hand(loan):
    # Normal year has severity 2.4. Stage 1 business loan, no collateral, owes 42% of a year's income (x1.1)
    chance = 0.015 * (1 + 2.4 * 0.08) * 1.1
    share_lost = 0.65 * (1 + 2.4 * 0.03)
    assert loss(StressTestEngine([loan])) == pytest.approx(chance * share_lost * 50_000, abs=0.01)


def test_loan_still_running_is_unchanged(loan):
    assert loan.days_past_end == 0
    assert count_past_end_date_as_late([loan])[0].dpd == 5


def test_loan_past_its_end_date_counts_as_late(loan):
    old = replace(loan, disbursement_date=REPORT_DATE - timedelta(days=500))
    corrected = count_past_end_date_as_late([old])[0]
    assert corrected.dpd == old.days_past_end == 134  # 500 days less 12 months of 30.44 days
    assert (old.ifrs9_stage, corrected.ifrs9_stage) == (1, 3)


def test_two_loans_to_one_member_are_added_together(loan):
    two = [loan, replace(loan, loan_id="L2")]
    # Each loan alone is 42% of income (x1.1). Together they are 83% (x1.3)
    assert loss(MemberDebtEngine(two)) == pytest.approx(loss(StressTestEngine(two)) * 1.3 / 1.1, rel=1e-4)


def test_worsening_moves_a_tenth_of_the_chance(loan):
    # Stage 2 business loans default four times as often: 0.9 x 1 + 0.1 x 4
    assert loss(WorseningEngine([loan])) == pytest.approx(loss(StressTestEngine([loan])) * 1.3, rel=1e-4)


def test_factors_scale_the_loss(loan):
    half = loss(StressTestEngine([loan], pd_factor=0.5))
    assert half == pytest.approx(loss(StressTestEngine([loan])) / 2, rel=1e-3)


def test_half_the_share_lost_is_half_even_at_the_cap(loan):
    # With no collateral, the share lost in the very bad year is at its 95% cap
    severe = SCENARIOS["severe"]
    assert StressTestEngine([loan]).stress_one_loan(loan, severe)["lgd"] == 0.95
    assert StressTestEngine([loan], lgd_factor=0.5).stress_one_loan(loan, severe)["lgd"] == 0.475


def test_steady_unsecured_loans_keep_the_starting_share(loan):
    assert SteadyUnsecuredEngine([loan]).stress_one_loan(loan, SCENARIOS["severe"])["lgd"] == 0.65
