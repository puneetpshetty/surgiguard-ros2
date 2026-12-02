"""Planar velocity-level safety filter. SI units: metres, seconds.
No clinical safety guarantees; the model assumes single-integrator tip motion.
"""
import numpy as np


def project_velocity(desired, normals, bounds, vmax):
    """Exact 2-D Euclidean projection onto intersecting linear halfspaces.
    Inequalities A @ v >= b include component-wise velocity limits.
    Return (velocity, feasible); zero is an explicit fallback, not a guarantee.
    """
    a = np.asarray(normals, dtype=float).reshape(-1, 2)
    b = np.asarray(bounds, dtype=float)
    a = np.vstack((a, [[1,0],[-1,0],[0,1],[0,-1]]))
    b = np.r_[b, [-vmax]*4]
    d = np.asarray(desired, dtype=float)
    if not np.all(np.isfinite(np.r_[a.ravel(), b, d])):
        return np.zeros(2), False
    if np.all(a@d >= b-1e-10):
        return d.copy(), True
    # In two dimensions the optimum is interior, on one edge, or at a vertex.
    denom = np.einsum('ij,ij->i',a,a)
    valid = denom > 1e-14
    edges = d + ((b-a@d)/np.where(valid,denom,1))[:,None]*a
    i,j=np.triu_indices(len(a),1)
    det=a[i,0]*a[j,1]-a[i,1]*a[j,0]
    keep=np.abs(det)>1e-12; i,j,det=i[keep],j[keep],det[keep]
    vertices=np.column_stack(((b[i]*a[j,1]-a[i,1]*b[j])/det,
                              (a[i,0]*b[j]-b[i]*a[j,0])/det))
    candidates=np.vstack((edges[valid],vertices))
    feasible=candidates[np.all(candidates@a.T>=b-1e-9,axis=1)]
    if not len(feasible): return np.zeros(2), False
    return feasible[np.argmin(np.sum((feasible-d)**2,axis=1))], True


def barrier(p, center, radius, margin, obstacle_velocity, alpha=9.0):
    """h = norm(p-c)-radius-margin; n·v >= n·c_dot-alpha*h.
    Margin treated as constant within step. Not a proof under changing margins.
    """
    delta=np.asarray(p)-np.asarray(center); dist=np.linalg.norm(delta)
    n=delta/max(dist,1e-12)
    h=dist-radius-margin
    return n, float(n@obstacle_velocity-alpha*h)
