"""Queueing theory and SimPy discrete-event simulation of inspection cells.

Generate arrivals/service draws once per replication and share them across
staffing policies (common random numbers). No warm-up observations in steady-
state estimates; finite arrivals drained to completion. Real shifts require
transients, operator breaks, downtime, rework and measured distributions.
"""
from __future__ import annotations
import json
import math
import numpy as np
from scipy.stats import t


def mmc(arrivals_per_h,service_per_h,servers):
    """M/M/c Erlang C: Poisson arrivals, exponential service, FCFS steady state."""
    if (not np.isfinite([arrivals_per_h,service_per_h]).all() or arrivals_per_h<=0
            or service_per_h<=0 or type(servers)!=int or servers<1):
        raise ValueError("Positive arrival/service rates and integer server count required")
    offered=arrivals_per_h/service_per_h
    rho=offered/servers
    if rho>=1:
        return {"utilization":rho,"stable":False,"P_wait":None,"Wq_minutes":None,"Lq":None}
    numerator=offered**servers/(math.factorial(servers)*(1-rho))
    p_wait=numerator/(sum(offered**k/math.factorial(k) for k in range(servers))+numerator)
    wq_hours=p_wait/(servers*service_per_h-arrivals_per_h)
    return {"utilization":rho,"stable":True,"P_wait":p_wait,
            "Wq_minutes":wq_hours*60,"Lq":arrivals_per_h*wq_hours}


def generate(seed,arrival_rate=9.,service_rate=6.,hours=160.,bursty=False):
    """Times in hours, seeded per replication; synthetic demand only.

    Bursty mixture: short/long interarrival times with same expected mean.
    Service times are exponentially distributed in both experiments.
    """
    if not np.isfinite([arrival_rate,service_rate,hours]).all() or min(arrival_rate,service_rate,hours)<=0:
        raise ValueError("Positive rates and duration required")
    rng=np.random.default_rng(seed)
    arrivals=[]; services=[]; now=0.
    while True:
        scale=(.25 if rng.random()<.75 else 3.25) if bursty else 1.
        now+=rng.exponential(scale/arrival_rate)
        if now>=hours:
            break
        arrivals.append(now); services.append(rng.exponential(1/service_rate))
    return np.array(arrivals),np.array(services)


def simulate(arrivals,services,servers,warmup=40.):
    """SimPy events advance a shared clock; resource requests wait FIFO."""
    import simpy
    arrival=np.asarray(arrivals,dtype=float); service=np.asarray(services,dtype=float)
    if (arrival.shape!=service.shape or arrival.ndim!=1 or not len(arrival)
            or not np.isfinite(arrival).all() or not np.isfinite(service).all()
            or (np.diff(arrival)<0).any() or (arrival<0).any() or (service<=0).any()
            or type(servers)!=int or servers<1 or not np.isfinite(warmup) or warmup<0):
        raise ValueError("Invalid arrivals/service/capacity")
    env=simpy.Environment()
    resource=simpy.Resource(env,capacity=servers)
    records=[]
    def part(arrival_time,service_time):
        yield env.timeout(arrival_time-env.now)
        # At this point part has arrived; wait if no inspection station free.
        with resource.request() as request:
            yield request
            start=env.now
            yield env.timeout(service_time)
            if arrival_time>=warmup:
                records.append((start-arrival_time,env.now-arrival_time))
    for a,s in zip(arrival,service):
        env.process(part(float(a),float(s)))
    env.run()  # drain all jobs; don't drop late departures or censored waits
    if not records:
        raise ValueError("No measured arrivals after warm-up")
    waits,sojourn=np.asarray(records).T
    return {"parts":len(waits),"mean_wait_min":float(waits.mean()*60),
            "p95_wait_min":float(np.quantile(waits,.95)*60),"mean_sojourn_min":float(sojourn.mean()*60),
            "fraction_waiting":float(np.mean(waits>1e-10))}


def ci(values):
    """Student-t interval over independent replication means, not job rows."""
    a=np.asarray(values,dtype=float)
    if a.ndim!=1 or len(a)<2 or not np.isfinite(a).all():
        raise ValueError("Need independent replication statistics")
    mean=float(a.mean()); half=float(t.ppf(.975,len(a)-1)*a.std(ddof=1)/np.sqrt(len(a)))
    return {"mean":mean,"ci95":[mean-half,mean+half],"replications":len(a)}


def run():
    result={}
    for bursty in (False,True):
        by_server={2:[],3:[]}
        for rep in range(16):
            a,s=generate(42+rep,bursty=bursty)
            for servers in by_server:
                by_server[servers].append(simulate(a,s,servers))
        summary={}
        for servers,rows in by_server.items():
            summary[str(servers)]={"analytic_mmc":mmc(9.,6.,servers) if not bursty else None,
                "mean_wait_min":ci([r["mean_wait_min"] for r in rows]),
                "mean_of_rep_p95_wait_min":ci([r["p95_wait_min"] for r in rows]),
                "parts_observed":sum(r["parts"] for r in rows)}
        paired=[a["mean_wait_min"]-b["mean_wait_min"] for a,b in zip(by_server[2],by_server[3])]
        summary["paired_wait_reduction_min"]=ci(paired)
        # Illustrative opportunity cost, not verified throughput/revenue.
        wait_value_usd_per_part_hour=30.
        extra_station_hourly_cost=40.
        benefit=9.*summary["paired_wait_reduction_min"]["mean"]/60*wait_value_usd_per_part_hour
        summary["illustrative_hourly_economics"]={"wait_value_usd_per_part_hour":wait_value_usd_per_part_hour,
            "extra_station_usd_per_hour":extra_station_hourly_cost,"avoided_wait_value_usd_per_hour":benefit,
            "net_usd_per_hour":benefit-extra_station_hourly_cost}
        result["bursty" if bursty else "exponential"]=summary
    return {"synthetic":True,"seeds":list(range(42,58)),"hours_arrivals":160,"warmup_h":40,
            "arrival_rate_per_h":9.,"service_rate_per_h_per_station":6.,
            "results":result,"one_station_unstable":mmc(9.,6.,1)}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
