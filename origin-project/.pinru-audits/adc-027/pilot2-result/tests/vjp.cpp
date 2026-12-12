#include "ad/tape.hpp"
#include <iostream>
#include <functional>
using namespace ad;
void check(bool b){if(!b)throw std::runtime_error("vjp check failed");}
void near(double a,double b,double tol=1e-9){check(std::abs(a-b)<=tol);}
void fails(const std::function<void()>& f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}check(caught);}
int main(){
 size_t baseline=Memory::live;
 {
 Graph g;auto x=g.leaf({.1,.2,.3,.4}),z=g.leaf({1,2}),empty=g.leaf({});
 auto v=g.view(x,1,3,0),w=g.view(x,0,3),a=g.tanh(w),r=g.sum(g.mul(v,a)),s=g.sum(g.mul(w,w));
 g.backward(s);auto saved=g.grad(x);auto result=g.vjp({r,s,r},{2,-.3,-.5},{x,z,empty,x});
 check(saved==g.grad(x));check(g.grad(z).empty());check(result[0]==result[3]);check(result[1]==std::vector<double>({0,0}));check(result[2].empty());
 std::vector<double> values{.1,.2,.3,.4};
 auto loss=[](const std::vector<double>& t){double y=0;for(size_t i=0;i<3;++i)y+=1.5*t[1]*std::tanh(t[i])-.3*t[i]*t[i];return y;};
 for(size_t i=0;i<4;++i){auto p=values,m=values;p[i]+=1e-6;m[i]-=1e-6;near(result[0][i],(loss(p)-loss(m))/2e-6);}
 check(result==g.vjp({r,s,r},{2,-.3,-.5},{x,z,empty,x}));
 check(g.vjp({}, {}, {x})[0]==std::vector<double>(4,0));
 fails([&]{g.vjp({r},{},{x});});fails([&]{g.vjp({999},{1},{x});});
 fails([&]{g.vjp({r},{1},{999});});fails([&]{g.vjp({r},{1},{a});});fails([&]{g.vjp({x},{1},{x});});
 check(result==g.vjp({r,s,r},{2,-.3,-.5},{x,z,empty,x}));check(saved==g.grad(x));
 auto independent=g.sum(g.mul(z,z));g.assign(x,{9,9,9,9});
 fails([&]{g.vjp({r,independent},{1,1},{x,z});});check(saved==g.grad(x));
 auto good=g.vjp({independent},{1},{x,z});check(good[0]==std::vector<double>(4,0));near(good[1][0],2);near(good[1][1],4);
 }
 {Graph g;auto x=g.leaf({.2,.3});auto a=g.tanh(x);auto r=g.sum(g.mul(a,a));auto expected=g.vjp({r},{1},{x});g.drop_activation(a);check(expected==g.vjp({r},{1},{x}));g.assign(x,{1,1});fails([&]{g.vjp({r},{1},{x});});}
 {Graph g;auto x=g.leaf({.2});auto a=g.tanh(x),s=g.sum(a);auto external=g.get(a);external.assign({.7});fails([&]{g.vjp({s},{1},{x});});}
 {Graph g;auto x=g.leaf({});auto r=g.sum(x);check(g.vjp({r},{1},{x})[0].empty());}
 {Graph g;auto x=g.leaf({2});near(g.vjp({x,x},{2,3},{x})[0][0],5);g.backward(x,false);fails([&]{g.vjp({x},{1},{x});});}
 check(Memory::live==baseline);std::cout<<"vjp boundaries, finite differences, repeat, failure recovery, version isolation passed\n";
}
