"""Finite visibility graph for synthetic planar disc environments."""
import heapq
import numpy as np

def route(start, goal, centers, radii, samples=16, padding=.003):
    """Return collision-checked polyline or None; all dimensions in metres."""
    start, goal = np.asarray(start,float), np.asarray(goal,float)
    centers = np.asarray(centers,float).reshape(-1,2)
    radii = np.asarray(radii,float)
    if radii.shape != (len(centers),) or samples < 4 or padding <= 0 or np.any(radii<=0) or not np.all(np.isfinite(np.r_[start,goal,centers.ravel(),radii,padding])):
        raise ValueError("invalid geometry")
    def visible(a,b):
        delta=b-a
        t=np.clip((centers-a)@delta/max(delta@delta,1e-30),0,1)
        return bool(np.all(np.linalg.norm(a+t[:,None]*delta-centers,axis=1)>=radii-1e-12))
    if not visible(start,start) or not visible(goal,goal): return None
    if visible(start,goal): return np.array([start,goal])
    nodes=[start,goal]
    angles=np.arange(samples)*2*np.pi/samples
    unit=np.column_stack((np.cos(angles),np.sin(angles)))
    for c,r in zip(centers,radii):
        for p in c+(r/np.cos(np.pi/samples)+padding)*unit:
            if visible(p,p): nodes.append(p)
    graph=[[] for _ in nodes]
    for i,a in enumerate(nodes):
        for j in range(i):
            if visible(a,nodes[j]):
                w=float(np.linalg.norm(a-nodes[j]))
                graph[i].append((j,w));graph[j].append((i,w))
    dist={0:0.};prev={};queue=[(0.,0)]
    while queue:
        cost,i=heapq.heappop(queue)
        if cost>dist[i]:continue
        if i==1:
            path=[i]
            while path[-1]!=0:path.append(prev[path[-1]])
            return np.array([nodes[j] for j in reversed(path)])
        for j,w in graph[i]:
            if cost+w<dist.get(j,float('inf')):
                dist[j]=cost+w;prev[j]=i;heapq.heappush(queue,(cost+w,j))
    return None
