"""Work out how much a SACCO could lose on its loans in a normal, a bad and a very bad year.

The 2,000 loans are invented and the three situations are my own assumptions.
"""
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

REPORT_DATE = date(2026, 9, 30)  # fixed, so the loans are the same on every run
DAYS_PER_MONTH = 365.25 / 12
EQUITY_SHARE = 0.15              # assumed capital: 15% of loans before any losses
MIN_CAPITAL_RATIO = 0.10         # the minimum I test against


@dataclass
class Loan:
    loan_id: str
    member_id: str
    member_name: str
    branch: str
    product: str
    principal: float
    outstanding: float
    rate: float
    term_months: int
    dpd: int
    status: str
    disbursement_date: date
    collateral_value: float = 0.0
    sector: str = "General"
    county: str = "Nairobi"
    monthly_income: float = 0.0

    @property
    def ifrs9_stage(self) -> int:
        if self.status in ("Default", "Written-Off"):
            return 3
        if self.dpd > 90:
            return 3
        if self.dpd > 30 or self.status == "Restructured":
            return 2
        return 1

    @property
    def days_past_end(self) -> int:
        """Days since the loan should have been fully repaid. Zero if it still has time to run."""
        days_since_paid_out = (REPORT_DATE - self.disbursement_date).days
        return max(0, int(days_since_paid_out - self.term_months * DAYS_PER_MONTH))

    @property
    def loan_to_income(self) -> float:
        if self.monthly_income <= 0:
            return 0
        return self.outstanding / (self.monthly_income * 12)

    @property
    def collateral_coverage(self) -> float:
        if self.outstanding <= 0:
            return float('inf')
        return self.collateral_value / self.outstanding


class PortfolioGenerator:
    """Invent a loan book. Bigger incomes get bigger loans, and emergency loans run later than others."""

    BRANCHES = ["Nairobi CBD", "Westlands", "Mombasa", "Kisumu", "Nakuru",
                "Eldoret", "Nyeri", "Thika", "Machakos", "Kakamega"]
    PRODUCTS = ["Emergency", "Development", "School Fees", "Business", "Asset Finance"]
    SECTORS = ["Agriculture", "Trade", "Transport", "Education", "Manufacturing",
               "Services", "Construction", "Health", "Personal"]
    COUNTIES = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Kiambu",
                "Uasin Gishu", "Nyeri", "Machakos", "Kakamega", "Kilifi"]

    PRODUCT_PARAMS = {
        "Emergency":    {"rate_range": (0.12, 0.18), "term_range": (6, 12),  "max_multiple": 3},
        "Development":  {"rate_range": (0.12, 0.15), "term_range": (12, 48), "max_multiple": 5},
        "School Fees":  {"rate_range": (0.10, 0.14), "term_range": (6, 24),  "max_multiple": 4},
        "Business":     {"rate_range": (0.13, 0.16), "term_range": (12, 60), "max_multiple": 8},
        "Asset Finance": {"rate_range": (0.14, 0.18), "term_range": (24, 60), "max_multiple": 10},
    }

    KENYAN_NAMES = [
        "John Kamau", "Mary Wanjiku", "Peter Ochieng", "Grace Muthoni", "David Kiprop",
        "Sarah Atieno", "James Mwangi", "Faith Chebet", "Daniel Mutua", "Nancy Nyambura",
        "Patrick Kibet", "Ruth Achieng", "Samuel Njoroge", "Elizabeth Wambui", "Joseph Omondi",
        "Agnes Cherop", "Charles Kariuki", "Mercy Wangari", "Stephen Otieno", "Joyce Mwende",
        "Michael Odhiambo", "Catherine Wairimu", "George Wekesa", "Rose Chepkemoi", "Francis Ndung'u",
        "Anne Adhiambo", "Paul Kimani", "Monica Chelagat", "Robert Maina", "Esther Wanjiru",
    ]

    def __init__(self, seed: int = 42):
        self.rng = np.random.RandomState(seed)

    def generate(self, n_loans: int = 2000) -> list[Loan]:
        loans = []
        for i in range(n_loans):
            product = self.rng.choice(self.PRODUCTS, p=[0.15, 0.30, 0.15, 0.25, 0.15])
            params = self.PRODUCT_PARAMS[product]
            branch = self.rng.choice(self.BRANCHES)
            county = self.rng.choice(self.COUNTIES)
            sector = self.rng.choice(self.SECTORS)

            # Income: log-normal, median ~KES 70K
            income = self.rng.lognormal(mean=11.15, sigma=0.55)
            income = max(15_000, min(income, 500_000))

            # Loan amount: multiple of income, depends on product
            multiple = self.rng.uniform(1, params["max_multiple"])
            principal = round(income * multiple / 1000) * 1000
            principal = max(10_000, min(principal, 5_000_000))

            # Rate and term
            rate = self.rng.uniform(*params["rate_range"])
            term = self.rng.randint(params["term_range"][0], params["term_range"][1] + 1)

            # Disbursement date: last 3 years
            days_ago = self.rng.randint(30, 1095)
            disb_date = REPORT_DATE - timedelta(days=days_ago)

            # Amount still owed: falls over the term, with some noise, but never below 5% of the loan
            months_elapsed = min(days_ago // 30, term)
            repayment_fraction = months_elapsed / term
            noise = self.rng.uniform(0.8, 1.1)
            outstanding = principal * max(0.05, (1 - repayment_fraction) * noise)
            outstanding = round(outstanding / 100) * 100

            # DPD: exponential with product-dependent rate
            dpd_lambda = {"Emergency": 15, "Development": 8, "School Fees": 12,
                          "Business": 10, "Asset Finance": 6}
            dpd = int(self.rng.exponential(dpd_lambda[product]))
            # Higher DPD more likely for high loan-to-income
            lti = principal / (income * 12)
            if lti > 0.4:
                dpd = int(dpd * self.rng.uniform(1.0, 2.5))
            dpd = max(0, min(dpd, 365))

            # Status
            if dpd > 180 and self.rng.random() < 0.7:
                status = "Default"
            elif dpd > 270 and self.rng.random() < 0.5:
                status = "Written-Off"
            elif dpd > 90 and self.rng.random() < 0.15:
                status = "Restructured"
            else:
                status = "Active"

            # Collateral
            if product in ("Business", "Asset Finance"):
                collateral = principal * self.rng.uniform(0.5, 1.2)
            elif product == "Development":
                collateral = principal * self.rng.uniform(0.3, 0.8)
            else:
                collateral = 0

            name = self.rng.choice(self.KENYAN_NAMES)
            loan = Loan(
                loan_id=f"SAC-{i+1:05d}",
                member_id=f"MEM-{self.rng.randint(1, n_loans // 2):05d}",
                member_name=name,
                branch=branch,
                product=product,
                principal=principal,
                outstanding=outstanding,
                rate=round(rate, 4),
                term_months=term,
                dpd=dpd,
                status=status,
                disbursement_date=disb_date,
                collateral_value=round(collateral, -3),
                sector=sector,
                county=county,
                monthly_income=round(income, -2),
            )
            loans.append(loan)

        return loans


# Severity score weights: points added per unit of each macro variable.
# Only the part of a variable on the bad side of its threshold counts.
GDP_WEIGHT = 2.0              # per percentage point of negative GDP growth
INFLATION_THRESHOLD = 5       # inflation above this (%) counts as stress
INFLATION_WEIGHT = 1.0        # per point of inflation above the threshold
CBR_THRESHOLD = 10            # central bank rate above this (%) counts as stress
CBR_WEIGHT = 0.5              # per point of CBR above the threshold
UNEMPLOYMENT_WEIGHT = 1.5     # per point of rise in unemployment
DEPRECIATION_WEIGHT = 0.3     # per % of shilling depreciation
AGRI_WEIGHT = 0.8             # per % fall in agricultural output


@dataclass
class MacroScenario:
    """Economic scenario parameters for stress testing."""
    name: str
    description: str
    gdp_growth: float          # Annual GDP growth rate
    inflation: float           # Annual inflation rate
    cbr_rate: float            # Central Bank Rate
    unemployment_change: float  # Change in unemployment (pp)
    shilling_depreciation: float  # KES depreciation vs USD (%)
    agricultural_shock: float  # Agricultural output change (%)
    probability: float         # Scenario probability for weighted ECL

    @property
    def severity_score(self) -> float:
        """One number for how bad the scenario is: higher = worse."""
        gdp_points = max(0, -self.gdp_growth) * GDP_WEIGHT
        inflation_points = max(0, self.inflation - INFLATION_THRESHOLD) * INFLATION_WEIGHT
        cbr_points = max(0, self.cbr_rate - CBR_THRESHOLD) * CBR_WEIGHT
        unemployment_points = self.unemployment_change * UNEMPLOYMENT_WEIGHT
        depreciation_points = self.shilling_depreciation * DEPRECIATION_WEIGHT
        agri_points = max(0, -self.agricultural_shock) * AGRI_WEIGHT
        return (gdp_points + inflation_points + cbr_points
                + unemployment_points + depreciation_points + agri_points)


# Three hand-set scenarios. The values are my own assumptions, not taken from CBK or SASRA.
SCENARIOS = {
    "base": MacroScenario(
        name="Normal year",
        description="Current economic trajectory continues. GDP growth ~5%, inflation stabilising, stable KES.",
        gdp_growth=5.0, inflation=6.5, cbr_rate=10.0,
        unemployment_change=0.0, shilling_depreciation=3.0,
        agricultural_shock=0.0, probability=0.60,
    ),
    "adverse": MacroScenario(
        name="Bad year",
        description="Regional drought + global commodity shock. GDP slows, inflation spikes, KES weakens.",
        gdp_growth=2.0, inflation=10.5, cbr_rate=13.0,
        unemployment_change=3.0, shilling_depreciation=12.0,
        agricultural_shock=-15.0, probability=0.30,
    ),
    "severe": MacroScenario(
        name="Very bad year",
        description="Combined drought, political instability, global recession. Credit freeze, mass defaults.",
        gdp_growth=-1.5, inflation=14.0, cbr_rate=16.0,
        unemployment_change=7.0, shilling_depreciation=25.0,
        agricultural_shock=-30.0, probability=0.10,
    ),
}


# PD and LGD adjustment constants (all hand-set assumptions)
PD_PER_SEVERITY_POINT = 0.08  # each severity point raises PD by 8%
LTI_HIGH = 0.5                # loan-to-income above this is high-risk
LTI_HIGH_MULTIPLIER = 1.3     # PD multiplier for high loan-to-income
LTI_MEDIUM = 0.3              # loan-to-income above this is medium-risk
LTI_MEDIUM_MULTIPLIER = 1.1   # PD multiplier for medium loan-to-income
AGRI_SHOCK_TRIGGER = -10      # agricultural sector is hit when output falls by more than 10%
AGRI_SECTOR_SENSITIVITY = 2   # agriculture borrowers feel the output fall twice over
DEPRECIATION_TRIGGER = 10     # trade and transport are hit when the shilling loses more than 10%
MAX_PD = 0.99                 # cap so PD stays below 100%
LGD_PER_SEVERITY_POINT = 0.03  # collateral loses value under stress: 3% more LGD per severity point
MAX_LGD = 0.95                # cap on stressed LGD


class StressTestEngine:
    """Apply the situations to a loan book: loss = chance of default x share lost x amount owed."""

    # PD parameters by IFRS 9 stage and product
    STAGE_PD = {
        1: {"Emergency": 0.020, "Development": 0.012, "School Fees": 0.018,
            "Business": 0.015, "Asset Finance": 0.010},
        2: {"Emergency": 0.080, "Development": 0.050, "School Fees": 0.070,
            "Business": 0.060, "Asset Finance": 0.040},
        3: {"Emergency": 0.600, "Development": 0.500, "School Fees": 0.550,
            "Business": 0.450, "Asset Finance": 0.350},
    }

    # LGD by collateral status
    LGD = {
        "unsecured": 0.65,
        "partially_secured": 0.45,
        "fully_secured": 0.25,
    }

    def __init__(self, portfolio: list[Loan], pd_factor: float = 1.0, lgd_factor: float = 1.0):
        # The two factors scale the PD and LGD tables, to test what happens if they are wrong
        self.pd_factor = pd_factor
        self.lgd_factor = lgd_factor
        # Only Active and Restructured loans get an ECL; Default and Written-Off loans are left out
        active_loans = []
        for loan in portfolio:
            if loan.status in ("Active", "Restructured"):
                active_loans.append(loan)
        self.active = active_loans

    def _classify_collateral(self, loan: Loan) -> str:
        if loan.collateral_coverage >= 0.8:
            return "fully_secured"
        elif loan.collateral_coverage >= 0.3:
            return "partially_secured"
        return "unsecured"

    def _lti_multiplier(self, loan: Loan) -> float:
        if loan.loan_to_income > LTI_HIGH:
            return LTI_HIGH_MULTIPLIER
        if loan.loan_to_income > LTI_MEDIUM:
            return LTI_MEDIUM_MULTIPLIER
        return 1.0

    def _sector_multiplier(self, loan: Loan, scenario: MacroScenario) -> float:
        if loan.sector == "Agriculture" and scenario.agricultural_shock < AGRI_SHOCK_TRIGGER:
            return 1.0 + abs(scenario.agricultural_shock) / 100 * AGRI_SECTOR_SENSITIVITY
        if loan.sector in ("Trade", "Transport") and scenario.shilling_depreciation > DEPRECIATION_TRIGGER:
            return 1.0 + scenario.shilling_depreciation / 100
        return 1.0

    def _get_pd(self, loan: Loan, scenario: MacroScenario) -> float:
        """Scenario-adjusted probability of default for one loan."""
        base_pd = self.STAGE_PD[loan.ifrs9_stage][loan.product] * self.pd_factor

        macro_multiplier = 1.0 + scenario.severity_score * PD_PER_SEVERITY_POINT
        lti_multiplier = self._lti_multiplier(loan)
        sector_multiplier = self._sector_multiplier(loan, scenario)

        prob_default = base_pd * macro_multiplier * lti_multiplier * sector_multiplier
        return min(prob_default, MAX_PD)

    def _get_lgd(self, loan: Loan, scenario: MacroScenario) -> float:
        """Scenario-adjusted loss given default for one loan."""
        base_lgd = self.LGD[self._classify_collateral(loan)] * self.lgd_factor
        collateral_haircut = 1.0 + scenario.severity_score * LGD_PER_SEVERITY_POINT
        return min(base_lgd * collateral_haircut, MAX_LGD)

    def stress_one_loan(self, loan: Loan, scenario: MacroScenario) -> dict:
        """PD, LGD and ECL for one loan under one scenario."""
        prob_default = self._get_pd(loan, scenario)
        lgd = self._get_lgd(loan, scenario)
        ead = loan.outstanding
        ecl = prob_default * lgd * ead

        return {
            "loan_id": loan.loan_id,
            "member": loan.member_name,
            "branch": loan.branch,
            "product": loan.product,
            "sector": loan.sector,
            "outstanding": loan.outstanding,
            "stage": loan.ifrs9_stage,
            "dpd": loan.dpd,
            "pd": round(prob_default, 6),
            "lgd": round(lgd, 4),
            "ead": ead,
            "ecl": round(ecl, 2),
            "provision_rate": round(ecl / ead, 6) if ead > 0 else 0,
            "collateral_status": self._classify_collateral(loan),
            "lti": round(loan.loan_to_income, 4),
        }

    def summarise_group(self, rows: list) -> dict:
        """Count, outstanding, ECL and provision rate for a list of loan results."""
        outstanding = sum(r["outstanding"] for r in rows)
        ecl = sum(r["ecl"] for r in rows)
        provision_rate = ecl / outstanding if outstanding > 0 else 0
        return {
            "count": len(rows),
            "outstanding": outstanding,
            "ecl": ecl,
            "provision_rate": provision_rate,
        }

    def summarise_by(self, loan_results: list, column: str) -> dict:
        """One summary per distinct value of `column` (product, branch or sector)."""
        summary = {}
        groups = {}
        for row in loan_results:
            groups.setdefault(row[column], []).append(row)
        for value in sorted(groups):
            summary[value] = self.summarise_group(groups[value])
        return summary

    def summarise_stages(self, loan_results: list, total_outstanding: float) -> dict:
        """Same summary per IFRS 9 stage, plus average PD and LGD and share of the portfolio."""
        stage_summary = {}
        for stage in [1, 2, 3]:
            rows = [r for r in loan_results if r["stage"] == stage]
            summary = self.summarise_group(rows)
            summary["avg_pd"] = np.mean([r["pd"] for r in rows]) if rows else 0
            summary["avg_lgd"] = np.mean([r["lgd"] for r in rows]) if rows else 0
            summary["pct_of_portfolio"] = (
                summary["outstanding"] / total_outstanding if total_outstanding > 0 else 0
            )
            stage_summary[f"Stage {stage}"] = summary
        return stage_summary

    def top_10_concentration(self, loan_results: list, total_outstanding: float) -> float:
        """Share of all lending held by the ten largest loans."""
        balances = sorted([r["outstanding"] for r in loan_results], reverse=True)
        return sum(balances[:10]) / total_outstanding if total_outstanding > 0 else 0

    def run_scenario(self, scenario: MacroScenario) -> dict:
        """Run one scenario over the active loans and summarise the losses."""
        loan_results = []
        for loan in self.active:
            loan_results.append(self.stress_one_loan(loan, scenario))
        total_outstanding = sum(loan.outstanding for loan in self.active)
        total_ecl = sum(r["ecl"] for r in loan_results)

        portfolio_metrics = {
            "scenario": scenario.name,
            "probability": scenario.probability,
            "severity_score": round(scenario.severity_score, 2),
            "total_loans": len(loan_results),
            "total_outstanding": total_outstanding,
            "total_ecl": total_ecl,
            "aggregate_provision_rate": total_ecl / total_outstanding if total_outstanding > 0 else 0,
            "top_10_concentration": self.top_10_concentration(loan_results, total_outstanding),
            "macro_params": {
                "gdp_growth": scenario.gdp_growth,
                "inflation": scenario.inflation,
                "cbr_rate": scenario.cbr_rate,
                "unemployment_change": scenario.unemployment_change,
                "kes_depreciation": scenario.shilling_depreciation,
                "agricultural_shock": scenario.agricultural_shock,
            },
        }

        return {
            "portfolio": portfolio_metrics,
            "stages": self.summarise_stages(loan_results, total_outstanding),
            "products": self.summarise_by(loan_results, "product"),
            "branches": self.summarise_by(loan_results, "branch"),
            "sectors": self.summarise_by(loan_results, "sector"),
            "loan_detail": loan_results,
        }

    def run_all_scenarios(self) -> dict:
        """Run all three scenarios and compute probability-weighted ECL."""
        all_results = {}
        weighted_ecl = 0

        for key, scenario in SCENARIOS.items():
            result = self.run_scenario(scenario)
            all_results[key] = result
            weighted_ecl += result["portfolio"]["total_ecl"] * scenario.probability

        base_outstanding = all_results["base"]["portfolio"]["total_outstanding"]
        weighted_rate = weighted_ecl / base_outstanding if base_outstanding > 0 else 0

        components = {}
        for key, scenario in SCENARIOS.items():
            scenario_ecl = all_results[key]["portfolio"]["total_ecl"]
            components[key] = {
                "ecl": scenario_ecl,
                "weight": scenario.probability,
                "contribution": scenario_ecl * scenario.probability,
            }

        all_results["weighted_ecl"] = {
            "total_ecl": weighted_ecl,
            "provision_rate": weighted_rate,
            "components": components,
        }

        return all_results


def capital_ratio(total_ecl: float, total_outstanding: float, equity_share: float = EQUITY_SHARE) -> float:
    """Capital left after the losses, as a share of all loans."""
    return equity_share - total_ecl / total_outstanding
