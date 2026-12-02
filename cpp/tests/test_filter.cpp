#include "safety_filter.hpp"
#include <cassert>
#include <iostream>
#include <random>
using namespace surgiguard;
int main(){
  auto a=project({-1,-1},{{{1,0},.1},{{0,1},.2}},.5);
  assert(a.feasible && std::abs(a.velocity[0]-.1)<1e-8 && std::abs(a.velocity[1]-.2)<1e-8);
  assert(!project({0,0},{{{1,0},1},{{-1,0},1}},.5).feasible);
  std::mt19937 gen(42);std::uniform_real_distribution<double> u(-1,1);
  for(int i=0;i<1000;++i){
    std::vector<Halfspace> h{{{1,0},-.1},{{0,1},-.2},{{-1,-1},-.3}};
    auto r=project({u(gen),u(gen)},h,.5);assert(r.feasible);
    for(auto c:h)assert(dot(c.n,r.velocity)>=c.b-1e-8);
    assert(std::abs(r.velocity[0])<=.50000001 && std::abs(r.velocity[1])<=.50000001);
  }
  std::cout<<"C++ filter: 1000 randomized feasibility cases + analytic cases passed\n";
}
