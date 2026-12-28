"""Educational receding-horizon optimization for facility energy scheduling.

A scalar thermal buffer (not actual equipment). Linear dynamics and tariffs
are fabricated. Never use this code to actuate physical machinery or HVAC;
certified controls and reviewed limits are independent of analytics.
"""
from __future__ import annotations
import json
import numpy as np
from projects.optimization.model import Model

CAPACITY=12.  # thermal buffer kWh equivalent
MAX_INPUT=8.  # kWh per one-hour interval
MIN_STOCK=2.
EFFICIENCY=.9
HORIZON=4


def plan(stock,forecast,tariffs,terminal=MIN_STOCK):
    forecast=np.asarray(forecast,dtype=float); tariffs=np.asarray(tariffs,dtype=float)
    if (forecast.shape!=tariffs.shape or forecast.ndim!=1 or not len(forecast)
            or not np.isfinite(forecast).all() or not np.isfinite(tariffs).all()
            or (forecast<0).any() or (tariffs<0).any() or not MIN_STOCK<=stock<=CAPACITY
            or not MIN_STOCK<=terminal<=CAPACITY):
        raise ValueError("Invalid thermal-buffer planning contract")
    model=Model(); controls=[]; prev=None
    for k,(draw,tariff) in enumerate(zip(forecast,tariffs)):
        control=model.var(f"input_{k}_kWh",cost=tariff,upper=MAX_INPUT)
        end=model.var(f"buffer_{k}_kWh",lower=terminal if k==len(forecast)-1 else MIN_STOCK,
                      upper=CAPACITY)
        # s_(t+1)=s_t+eff*u_t-d_t. Future thermal load is a forecast.
        if prev is None:
            rhs=stock-draw; terms={end:1,control:-EFFICIENCY}
        else:
            rhs=-draw; terms={end:1,prev:-1,control:-EFFICIENCY}
        model.row(f"thermal_balance_{k}",terms,lower=rhs,upper=rhs)
        controls.append(control); prev=end
    x,info=model.solve()
    return x[controls],info


def run():
    # Deterministic future load/tariff for a transparent perfect-information
    # comparison. In reality update forecasts and observe state, not future actuals.
    actual=np.array([3.,3.,4.,5.,4.,3.,2.,3.,5.,3.,4.,3.])
    tariff=np.array([.10,.10,.12,.45,.55,.50,.15,.10,.12,.60,.40,.10])
    initial=6.
    def simulate(optimize):
        stock=initial; records=[]
        for t,(draw,price) in enumerate(zip(actual,tariff)):
            end=min(t+HORIZON,len(actual))
            if optimize:
                inputs,_=plan(stock,actual[t:end],tariff[t:end],
                              terminal=initial if end==len(actual) else MIN_STOCK)
                control=float(inputs[0]) # apply first action in toy simulation, replan next interval
            else:
                control=float(draw/EFFICIENCY) # maintain same buffer level
            stock+=EFFICIENCY*control-draw
            if not MIN_STOCK-1e-6<=stock<=CAPACITY+1e-6 or not 0<=control<=MAX_INPUT+1e-6:
                raise RuntimeError("Unsafe/infeasible proposed state in toy simulation")
            records.append({"hour":t,"input_kwh":control,"stock_kwh":stock,"price_usd_per_kwh":float(price),
                            "cost_usd":control*price})
        return {"total_cost_usd":float(sum(r["cost_usd"] for r in records)),
                "end_buffer_kwh":float(stock),"input_kwh":float(sum(r["input_kwh"] for r in records)),
                "trace":records}
    return {"synthetic":True,"perfect_known_load_demo":True,"baseline":simulate(False),"mpc":simulate(True)}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
