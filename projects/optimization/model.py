"""Small named linear-model builder and independent feasibility audit.

All problems are expressed as MINIMIZATION. To maximize profit, negate
profit coefficients. The solver's status is not a substitute for checking
the proposed variables against the original bounds and rows.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from math import inf
import time
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint, linprog

TOL = 1e-6


@dataclass
class Model:
    names: list[str] = field(default_factory=list)
    costs: list[float] = field(default_factory=list)
    lower: list[float] = field(default_factory=list)
    upper: list[float] = field(default_factory=list)
    integer: list[int] = field(default_factory=list)
    rows: list[tuple[str, dict[int,float], float, float]] = field(default_factory=list)

    def var(self, name, cost=0., lower=0., upper=inf, integer=False):
        """Return a column index. Declare binary as integer with bounds [0, 1]."""
        if (name in self.names or not np.isfinite(cost) or np.isnan(lower)
                or np.isnan(upper) or lower>upper or lower==inf or upper==-inf):
            raise ValueError(f"Invalid or duplicate variable: {name}")
        self.names.append(name)
        self.costs.append(float(cost))
        self.lower.append(float(lower))
        self.upper.append(float(upper))
        self.integer.append(int(integer))
        return len(self.names)-1

    def row(self, name, terms, lower=-inf, upper=inf):
        """A single bound pair: lower <= sum(coeff * decision) <= upper."""
        if (name in [r[0] for r in self.rows] or np.isnan(lower)
                or np.isnan(upper) or lower>upper or lower==inf or upper==-inf
                or any(not isinstance(i,int) or not 0<=i<len(self.names)
                       or not np.isfinite(v) for i,v in terms.items())):
            raise ValueError(f"Invalid or duplicate constraint: {name}")
        self.rows.append((name,dict(terms),float(lower),float(upper)))

    def matrix(self):
        matrix=np.zeros((len(self.rows),len(self.names)))
        for j,(_,terms,_,_) in enumerate(self.rows):
            for i,coefficient in terms.items():
                matrix[j,i]=coefficient
        return matrix

    def audit(self, values, tolerance=TOL):
        """Check original units; use tighter/scaled tolerances in real contracts."""
        x=np.asarray(values,dtype=float)
        if x.shape!=(len(self.names),) or not np.isfinite(x).all():
            raise ValueError("Malformed solution")
        violations=[]
        for i,name in enumerate(self.names):
            if x[i]<self.lower[i]-tolerance or x[i]>self.upper[i]+tolerance:
                violations.append(f"bound:{name}")
            if self.integer[i] and abs(x[i]-round(x[i]))>tolerance:
                violations.append(f"integrality:{name}")
        activity=self.matrix()@x
        for (name,_,lo,hi),actual in zip(self.rows,activity):
            if actual<lo-tolerance or actual>hi+tolerance:
                violations.append(f"constraint:{name}")
        return violations

    def checked(self, values):
        errors=self.audit(values)
        if errors:
            raise ValueError("Infeasible solution: "+", ".join(errors))
        return np.asarray(values,dtype=float)

    def solve(self, time_limit=30.):
        """Use SciPy/HiGHS. Deliberately reject nonoptimal incumbents in labs.

        Production may accept a validated feasible incumbent with gap and
        deadline policy; never mistake timeout or infeasible for optimal.
        """
        if not self.names or not np.isfinite(time_limit) or time_limit<=0:
            raise ValueError("Need variables and a positive time budget")
        matrix=self.matrix()
        constraints=LinearConstraint(matrix,[r[2] for r in self.rows],[r[3] for r in self.rows])
        start=time.perf_counter()
        result=milp(c=self.costs,integrality=self.integer,
                    bounds=Bounds(self.lower,self.upper),constraints=constraints,
                    options={"time_limit":time_limit,"mip_rel_gap":0.})
        elapsed=time.perf_counter()-start
        if not result.success or result.status!=0 or result.x is None:
            raise RuntimeError(f"Solver stopped, status={result.status}: {result.message}")
        x=self.checked(result.x)
        # Round discrete decisions only AFTER independent tolerance checks.
        x=np.array([round(v) if integer else v for v,integer in zip(x,self.integer)])
        self.checked(x)
        objective=float(np.dot(self.costs,x))
        if not np.isclose(objective,result.fun,atol=TOL,rtol=1e-8):
            raise ValueError("Solver and recomputed objective disagree")
        gap=getattr(result,"mip_gap",None)
        return x,{"status":"optimal","objective_min":objective,
                  "mip_gap":float(gap) if gap is not None else None,
                  "solve_seconds":elapsed}

    def continuous_lp(self):
        """LP relaxation; return inequality-row shadow prices from linprog.

        Transform finite lower bounds into negative upper rows. Dual signs
        are for MINIMIZATION with transformed upper-bound RHS.
        Equalities are separate; no dual claim is made for integer models.
        """
        matrix=self.matrix()
        aub,bub,labels,aeq,beq=[],[],[],[],[]
        for coeff,(name,_,lo,hi) in zip(matrix,self.rows):
            if lo==hi:
                aeq.append(coeff); beq.append(lo)
            else:
                if np.isfinite(hi):
                    aub.append(coeff); bub.append(hi); labels.append(name+":upper")
                if np.isfinite(lo):
                    aub.append(-coeff); bub.append(-lo); labels.append(name+":negated_lower")
        start=time.perf_counter()
        result=linprog(self.costs,A_ub=np.array(aub) if aub else None,b_ub=bub or None,
                       A_eq=np.array(aeq) if aeq else None,b_eq=beq or None,
                       bounds=list(zip(self.lower,self.upper)),method="highs")
        elapsed=time.perf_counter()-start
        if not result.success or result.x is None:
            raise RuntimeError(f"LP did not solve: {result.message}")
        # The relaxation intentionally drops ONLY integrality. Verify every
        # original continuous bound and row, plus the objective.
        violations=[v for v in self.audit(result.x) if not v.startswith("integrality:")]
        if violations or not np.isclose(np.dot(self.costs,result.x),result.fun,atol=TOL,rtol=1e-8):
            raise ValueError(f"LP feasibility/objective audit failed: {violations}")
        return result.x,{"status":"optimal","objective_min":float(result.fun),"solve_seconds":elapsed,
                         "transformed_rhs_marginals":dict(zip(labels,map(float,result.ineqlin.marginals)))}
