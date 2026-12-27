"""MILP: choose integer production quantities under resource limits."""
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint

def solve():
    result=milp(c=[-5000,-7000],integrality=[1,1],bounds=Bounds([0,0],[np.inf,np.inf]),constraints=LinearConstraint([[8,12],[10,8],[2,3]],[-np.inf]*3,[480,400,120]))
    if not result.success: raise RuntimeError(result.message)
    return np.rint(result.x).astype(int),-result.fun

def expedite(p,loss,effect,cost): return p*loss*effect-cost
if __name__=='__main__': print('Production plan, margin:',solve()); print('Expediting expected benefit:',expedite(.8,25000,.6,3000))
