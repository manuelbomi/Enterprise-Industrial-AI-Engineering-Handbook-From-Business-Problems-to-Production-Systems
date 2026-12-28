"""ERP-style demand histories → rolling point forecasts / path scenarios → MILP.

Stock available before aggregated protection bucket (not a receipt-time or
multiechelon simulator). Actual future is NEVER used to choose orders.
"""
import numpy as np
import warnings
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from projects.forecasting.data import generate, asof_series
from projects.forecasting.point import forecast
from projects.optimization.inventory import SKUS, WINDOW, scenario_draws, initial_stock, plan, evaluate
from projects.capstones.common import write_reviews, emit


def run():
    panel=generate(seed=1421,per_segment=1)
    methods=("naive","mean","seasonal_naive","SES","Croston","SBA","TSB")
    selected={};point={};fallbacks=[]
    def point_forecast(sku,origin,method):
        history=asof_series(panel,sku,origin)
        # Non-converged SES is not silently presented as a successful fit.
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always",ConvergenceWarning)
            estimate=forecast(history,WINDOW,method)
        if any(issubclass(w.category,ConvergenceWarning) for w in seen):
            fallbacks.append({"sku":sku,"origin":origin,"method":method,"fallback":"mean"})
            return forecast(history,WINDOW,"mean")
        return estimate
    for sku in SKUS:
        errors={}
        # Each validation target follows the prefix used to predict it.
        for method in methods:
            errors[method]=float(sum(np.abs(point_forecast(sku,o,method)
                                   -asof_series(panel,sku,o+WINDOW)[-WINDOW:]).sum()
                                     for o in (48,54,60,66)))
        selected[sku]=min(errors,key=errors.get)
        actual=np.concatenate([asof_series(panel,sku,o+WINDOW)[-WINDOW:] for o in (84,90)])
        predicted={name:np.concatenate([point_forecast(sku,o,name) for o in (84,90)])
                   for name in ("naive",selected[sku])}
        point[sku]={"selected":selected[sku],"validation_absolute_error":errors,
                    "test_actual_units":float(actual.sum()),
                    "test_absolute_error":{k:float(np.abs(v-actual).sum()) for k,v in predicted.items()}}
    outcomes=[];proposals=[]
    for origin in (84,90):
        stock=initial_stock(panel,origin)
        # Deterministic baseline uses trailing mean × window, then SAME hard
        # constraints/solver as the stochastic plan. No realized future.
        baseline_d=np.array([[asof_series(panel,s,origin)[-12:].mean()*WINDOW for s in SKUS]])
        paths=scenario_draws(panel,origin,24,1422+origin)
        baseline,_=plan(baseline_d,stock)
        candidate,_=plan(paths,stock)
        actual=np.array([[asof_series(panel,s,origin+WINDOW)[-WINDOW:].sum() for s in SKUS]])
        row={"origin":origin,"stock":stock.tolist(),"actual_demand":actual[0].tolist(),
             "baseline_order":baseline.tolist(),"candidate_order":candidate.tolist(),
             "baseline_realized":evaluate(baseline,stock,actual),
             "candidate_realized":evaluate(candidate,stock,actual)}
        outcomes.append(row)
        for sku,quantity in zip(SKUS,candidate):
            if quantity: proposals.append((f"{origin}-{sku}",{"sku":sku,"proposed_qty":int(quantity)}))
    return {"seed":1421,"sku_count":len(SKUS),"months_per_sku":96,"point_forecasts":point,
            "point_fallbacks":fallbacks,"scenario_count_per_origin":24,"planning":outcomes,
            "ledger":write_reviews("parts-demo","purchase-proposal",proposals,"scenario-milp-v1"),
            "note":"Point forecast comparison is separate from Volume 06 empirical paths used by MILP; no neural claims."}


if __name__=="__main__":emit(run)
