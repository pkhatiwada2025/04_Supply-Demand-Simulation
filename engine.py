"""Deterministic AC-bus energy balance; interval-start JST, kWh/30 min."""
from dataclasses import dataclass
from math import isfinite
from datetime import datetime,timedelta

@dataclass(frozen=True)
class Battery:
    capacity: float=0.0
    pcs: float=0.0
    minimum: float=0.15
    maximum: float=1.0
    initial: float=0.5
    eta_charge: float=0.95
    eta_discharge: float=0.95
    def validate(self):
        if not all(isfinite(x) for x in vars(self).values()): raise ValueError('Non-finite battery parameter')
        if self.capacity<0 or self.pcs<0 or not 0<=self.minimum<=self.initial<=self.maximum<=1 or not 0<self.eta_charge<=1 or not 0<self.eta_discharge<=1: raise ValueError('Invalid battery capacity, SOC or efficiency')

def simulate(demand,pv,chp=None,battery=Battery(),allocation='proportional'):
    battery.validate(); b=battery; demand=list(demand); pv=list(pv); chp=[0.0]*len(demand) if chp is None else list(chp)
    if not len(demand)==len(pv)==len(chp) or not demand: raise ValueError('Profiles must be nonempty and equal length')
    if allocation not in ('proportional','pv_first','chp_first'): raise ValueError('Unknown allocation')
    lo=b.capacity*b.minimum; hi=b.capacity*b.maximum; soc=b.capacity*b.initial; limit=b.pcs*0.5
    result=[]
    for d,p,c in zip(demand,pv,chp):
        if not all(isfinite(v) and v>=0 for v in (d,p,c)):raise ValueError('Missing, negative or non-finite input')
        g=p+c; direct=min(d,g); surplus=max(g-d,0); deficit=max(d-g,0)
        charge=min(surplus,max(0,(hi-soc)/b.eta_charge),limit)
        discharge=min(deficit,max(0,(soc-lo)*b.eta_discharge),limit)
        previous=soc; soc=soc+charge*b.eta_charge-discharge/b.eta_discharge
        buy=deficit-discharge; sell=surplus-charge
        pv_direct=direct*p/g if allocation=='proportional' and g else min(p,direct) if allocation=='pv_first' else max(0,direct-c) if allocation=='chp_first' else 0
        loss=charge*(1-b.eta_charge)+discharge*(1/b.eta_discharge-1)
        residual=g+buy+discharge-d-charge-sell
        assert abs(residual)<1e-7 and lo-1e-7<=soc<=hi+1e-7 and abs(g+buy-d-sell-loss-(soc-previous))<1e-7
        result.append(dict(demand_kwh=d,pv_kwh=p,chp_kwh=c,generation_kwh=g,direct_kwh=direct,pv_direct_kwh=pv_direct,chp_direct_kwh=direct-pv_direct,charge_kwh=charge,discharge_kwh=discharge,soc_kwh=soc,soc_pct=100*soc/b.capacity if b.capacity else 0,buy_kwh=buy,sell_kwh=sell,loss_kwh=loss,balance_error_kwh=residual))
    return result

def expand_hourly_energy(values):
    """Uniform split, explicitly approximate intrahour profile; preserves energy."""
    return [v/2 for v in values for _ in range(2)]

def flat_chp(rated_kw,annual_hours,n=17520):
    """Annual average mode only, not maintenance/seasonal dispatch."""
    if not 0<=annual_hours<=n/2 or rated_kw<0:raise ValueError('Invalid CHP conditions')
    return [rated_kw*annual_hours/n]*n

def check_timestamps(values):
    dates=[datetime.fromisoformat(str(v)) for v in values]
    if any(t.tzinfo is not None for t in dates):raise ValueError('Use local JST without timezone suffix')
    if any(t.minute not in (0,30) or t.second or t.microsecond for t in dates):raise ValueError('Not aligned to half hours')
    if any(b-a!=timedelta(minutes=30) for a,b in zip(dates,dates[1:])):raise ValueError('Duplicate, missing or unordered timestamps')
    return dates
