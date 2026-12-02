#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <vector>
namespace surgiguard {
using Vec=std::array<double,2>;
struct Halfspace { Vec n; double b; };
struct Result { Vec velocity; bool feasible; };
inline double dot(Vec a, Vec b) { return a[0]*b[0]+a[1]*b[1]; }
inline Result project(Vec d, std::vector<Halfspace> a, double vmax) {
  if (!std::isfinite(vmax)||vmax<0||!std::isfinite(d[0])||!std::isfinite(d[1])) return {{0,0},false};
  a.insert(a.end(),{{{1,0},-vmax},{{-1,0},-vmax},{{0,1},-vmax},{{0,-1},-vmax}});
  for (auto h:a) if (!std::isfinite(h.n[0])||!std::isfinite(h.n[1])||!std::isfinite(h.b)) return {{0,0},false};
  Result best{{0,0},false}; double cost=std::numeric_limits<double>::infinity();
  auto consider=[&](Vec p){
    for (auto h:a) if (dot(h.n,p)<h.b-1e-9) return;
    Vec e{p[0]-d[0],p[1]-d[1]}; double c=dot(e,e);
    if (c<cost) {cost=c;best={p,true};}
  };
  consider(d); if(best.feasible) return best;
  for (auto h:a) {double k=dot(h.n,h.n);if(k>1e-14){double l=(h.b-dot(h.n,d))/k;consider({d[0]+l*h.n[0],d[1]+l*h.n[1]});}}
  for (size_t i=0;i<a.size();++i) for(size_t j=i+1;j<a.size();++j) {
    auto x=a[i],y=a[j];double det=x.n[0]*y.n[1]-x.n[1]*y.n[0];
    if(std::abs(det)>1e-12)consider({(x.b*y.n[1]-x.n[1]*y.b)/det,(x.n[0]*y.b-x.b*y.n[0])/det});
  }
  return best;
}
}
