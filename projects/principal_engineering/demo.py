"""A synthetic principal-engineer decision packet, no services or external data."""
import json
from projects.principal_engineering.economics import (
    Maintenance, evaluate_cashflows, maintenance_sensitivity, inventory_value, conversion_margin,
)
from projects.principal_engineering.portfolio import Initiative, select_portfolio
from projects.principal_engineering.sourcing import Option, REQUIRED_GATES, compare
from projects.principal_engineering.pilot import simulate, analyze, planning_pairs, review_pilot
from projects.principal_engineering.kpis import oee, inventory_turns


def run():
    maintenance=Maintenance(200,5500,.8,.7,.6,650,75,85000).annual_cash()
    annual=maintenance["net_operating_cash_usd"]
    business=evaluate_cashflows(160000,[annual]*3,.1)
    # All portfolio values are illustrative incremental NPV, in thousands.
    # Foundation has negative standalone NPV but unlocks dependent initiatives.
    initiatives=[
        Initiative("data-foundation",80,4,-60),
        Initiative("predictive-maintenance",160,6,business["npv_usd"]/1000,("data-foundation",)),
        Initiative("quality-vision",125,6,190,("data-foundation",)),
        Initiative("parts-optimization",95,5,130,("data-foundation",)),
        Initiative("technician-search",50,3,35,("data-foundation",)),
        Initiative("unapproved-autonomy",20,1,500,(),False),
    ]
    portfolio=select_portfolio(initiatives,300,15)
    portfolio_tight=select_portfolio(initiatives,220,12)
    # Example vendor due diligence: 'buy' must not win on price or functionality
    # when data rights and exit proof are missing. Values aren't vendor quotes.
    passed={g:True for g in REQUIRED_GATES}
    options=[
        Option("build",160000,(85000,85000,85000),20000,passed,{"fit":4,"operability":3,"portability":5}),
        Option("buy",80000,(100000,100000,100000),35000,dict(passed,data_rights=None,exit_plan=False),
               {"fit":5,"operability":5,"portability":2}),
        Option("partner",110000,(95000,95000,95000),25000,passed,{"fit":4,"operability":4,"portability":3}),
    ]
    # Score ranking changes with declared weights; hard blockers never disappear.
    sourcing=compare(options,{"fit":.45,"operability":.4,"portability":.15})
    sourcing_portability=compare(options,{"fit":.3,"operability":.2,"portability":.5})
    pilot=analyze(simulate())
    return {"scope":"synthetic illustrative decision case; no actual manufacturer data",
            "maintenance":maintenance,"maintenance_financials":business,
            "uncertainty_scenarios":maintenance_sensitivity(),
            "inventory":inventory_value(50_000_000,.1,.22),
            "sales_incremental_margin_usd":conversion_margin(20_000,.015,250,35000),
            "oee":oee(480,420,.5,760,722),"inventory_turns":inventory_turns(120_000_000,50_000_000),
            "portfolio":portfolio,"portfolio_tight":portfolio_tight,
            "sourcing":sourcing,"sourcing_portability":sourcing_portability,
            "pilot":pilot,"pilot_seed":1301,"analysis_seed":1302,
            "illustrative_planning_pairs":planning_pairs(5,8),
            "pilot_review":review_pilot(pilot,5,{},minimum_pairs=planning_pairs(5,8))}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
