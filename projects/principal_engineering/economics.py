"""Incremental enterprise project economics, in USD unless otherwise stated.

Only model cash flows relative to a defined baseline; never confuse revenue,
gross margin, a balance-sheet release and yearly expense savings. This is an
illustrative pre-tax model, not an accounting treatment or investment advice.
"""
from dataclasses import dataclass
import math
import random


def nonnegative(value, name):
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")


def fraction(value, name):
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1")


@dataclass(frozen=True)
class Maintenance:
    incidents_per_year: float
    avoidable_loss_usd: float
    eligible_fraction: float
    adoption: float
    effectiveness: float
    inspections_per_year: float
    inspection_cost_usd: float
    platform_cost_usd: float

    def annual_cash(self):
        """Pre-tax incremental operating cash, assuming cash losses actually avoided.

        Effectiveness is the fraction prevented GIVEN that the action is taken;
        model recall is not effectiveness. Inspections are already the incremental
        number performed; do not multiply them by adoption a second time.
        """
        for key in ("incidents_per_year","avoidable_loss_usd","inspections_per_year",
                    "inspection_cost_usd","platform_cost_usd"):
            nonnegative(getattr(self,key),key)
        for key in ("eligible_fraction","adoption","effectiveness"):
            fraction(getattr(self,key),key)
        prevented = self.incidents_per_year*self.eligible_fraction*self.adoption*self.effectiveness
        avoided = prevented*self.avoidable_loss_usd
        inspections = self.inspections_per_year*self.inspection_cost_usd
        return {"expected_prevented_incidents":prevented,"gross_avoided_loss_usd":avoided,
                "inspection_cost_usd":inspections,"platform_cost_usd":self.platform_cost_usd,
                "net_operating_cash_usd":avoided-inspections-self.platform_cost_usd}


def conversion_margin(eligible_customers, incremental_conversion, contribution_usd, campaign_cost_usd):
    """Use causal incremental conversion, not propensity or gross revenue.

    Allow negative uplift. Contribution must already subtract variable fulfillment
    costs; the campaign cost is incremental and must not be double counted.
    """
    if not -1 <= incremental_conversion <= 1 or not math.isfinite(incremental_conversion):
        raise ValueError("invalid incremental conversion")
    for value in (eligible_customers,contribution_usd,campaign_cost_usd):
        nonnegative(value,"conversion input")
    return eligible_customers*incremental_conversion*contribution_usd-campaign_cost_usd


def inventory_value(current_inventory_usd, reduction_fraction, carrying_rate):
    """Separate a one-time release of working capital from recurring carrying cash."""
    nonnegative(current_inventory_usd,"inventory")
    fraction(reduction_fraction,"reduction")
    fraction(carrying_rate,"carrying rate")
    release = current_inventory_usd*reduction_fraction
    return {"one_time_working_capital_usd":release,"annual_carrying_cash_usd":release*carrying_rate}


def evaluate_cashflows(initial_usd, annual_cashflows, discount_rate):
    """End-of-year flows, zero tax/inflation unless caller includes them.

    Payback is the first point the undiscounted cumulative cash crosses zero;
    fractional years assume uniform cash accrual within that year. NPV discounts
    end-of-year flows instead. Multiple sign changes can make IRR misleading.
    """
    nonnegative(initial_usd,"initial")
    if not math.isfinite(discount_rate) or discount_rate <= -1:
        raise ValueError("discount_rate must exceed -1")
    flows = list(annual_cashflows)
    if not flows or any(not math.isfinite(x) for x in flows):
        raise ValueError("finite annual cash flows required")
    npv = -initial_usd+sum(cf/(1+discount_rate)**year for year,cf in enumerate(flows,1))
    cumulative = -initial_usd
    payback = 0.0 if initial_usd == 0 else None
    for year, cash in enumerate(flows,1):
        if payback is None and cumulative < 0 <= cumulative+cash and cash > 0:
            payback = year-1+(-cumulative/cash)
        cumulative += cash
    return {"npv_usd":npv,"undiscounted_net_usd":cumulative,
            "simple_roi":cumulative/initial_usd if initial_usd else None,"payback_years":payback}


def maintenance_sensitivity(seed=13, draws=2000):
    """Scenario analysis with explicit subjective ranges, not a fitted forecast.

    Shared adoption/effectiveness driver induces positive dependence; independently
    sampling all assumptions can understate risk. Triangular ranges are hypotheses.
    """
    if type(draws) is not int or draws < 2:
        raise ValueError("at least two draws")
    rng = random.Random(seed)
    npvs = []
    for _ in range(draws):
        adoption = rng.triangular(.45,.9,.7)
        effectiveness = .30+.45*adoption+rng.uniform(-.1,.1)
        loss = rng.triangular(3500,8000,5500)
        case = Maintenance(200,loss,.8,adoption,effectiveness,650,75,85000)
        annual = case.annual_cash()["net_operating_cash_usd"]
        npvs.append(evaluate_cashflows(160000,[annual]*3,.1)["npv_usd"])
    npvs.sort()
    # Empirical order statistics (nearest lower order), not a confidence interval.
    return {"draws":draws,"seed":seed,"p10_npv_usd":npvs[int(.1*(draws-1))],
            "median_npv_usd":npvs[(draws-1)//2],"p90_npv_usd":npvs[int(.9*(draws-1))],
            "fraction_npv_negative":sum(x<0 for x in npvs)/draws}
