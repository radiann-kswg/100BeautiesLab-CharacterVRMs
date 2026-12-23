"""Manufacture flush, rigid number inserts once in the core reference pose, in mm."""
import numpy as np
def seat(k,p,n):
    # Flatten the old 3D relief into a thin two-level curved print.
    x,y,z=p.T
    center=(p.min(0)+p.max(0))*.5
    height=306.3 if n=='30' else 314.8 if n in ('112','273') else 312.6
    u=.68 if n=='30' else .81
    x=x-center[0]
    z=(z-center[2])*u+height
    shell=173.98 if k.startswith('V2_') else 172.75
    y= -np.sqrt(shell**2-x*x-(z-174.7)**2)+(y-y.min())*.052
    return np.c_[x,y,z]
