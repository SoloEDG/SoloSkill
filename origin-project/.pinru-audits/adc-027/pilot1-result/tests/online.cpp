#include "ad/tape.hpp"
#include <iostream>
#include <cmath>
using namespace ad;
void check(bool p){if(!p)throw std::runtime_error("online check failed");}
void near(double a,double b){check(std::abs(a-b)<=1e-10);}
double loss(const std::vector<double>&x){double s=0;for(size_t i=0;i<x.size();i+=2){double t=std::tanh(x[i]);s+=t*t+t;}return s;}
int main(){size_t baseline=Memory::live;
 {std::vector<double>x{.1,.2,.3,.4,.5};Graph g(128);auto a=g.leaf(x);auto v=g.view(a,0,3,2);auto t=g.tanh(v);auto y=g.sum(g.add(g.mul(t,t),t));near(g.get(y).at(0),loss(x));g.backward(y);auto grad=g.grad(a);for(size_t i=0;i<x.size();++i){auto xp=x,xm=x;xp[i]+=1e-5;xm[i]-=1e-5;near(grad[i],(loss(xp)-loss(xm))/2e-5);}g.backward(y);for(size_t i=0;i<x.size();++i)near(g.grad(a)[i],2*grad[i]);check(g.activation_peak()<=128);g.zero_grad();g.backward(y,false);check(g.grad(a)==grad);}
 {Graph g(8);auto x=g.leaf({.2});auto a=g.tanh(x);auto held=g.get(a);check(g.external_bytes()==8);auto t=g.tanh(a);near(g.get(t).at(0),std::tanh(std::tanh(.2)));near(held.at(0),std::tanh(.2));check(g.activation_peak()<=8);held={};g.drop_all();auto count=g.size();bool e=false;try{g.tanh(a);}catch(const std::runtime_error&){e=true;}check(e&&g.size()==count);auto b=g.sum(x);g.backward(b);near(g.grad(x)[0],1);}
 {Graph g(32);auto x=g.leaf({.1,.2});auto a=g.tanh(x);auto held=g.get(a);auto s=g.sum(a);g.backward(s);auto before=g.grad(x);held.assign({.3,.4});bool e=false;try{g.backward(s);}catch(...){e=true;}check(e&&g.grad(x)==before);}
 {Graph g(48);auto x=g.leaf({.1,.2,.3});auto a=g.tanh(x);auto v=g.view(a,1,3,0);auto s=g.sum(v);g.drop_all();g.backward(s);near(g.grad(x)[1],3*(1-std::pow(std::tanh(.2),2)));near(g.grad(x)[0],0);auto before=g.grad(x);g.assign(x,{1,2,3});bool e=false;try{g.backward(s);}catch(...){e=true;}check(e&&g.grad(x)==before);}
 {Graph g(0);auto x=g.leaf({});auto y=g.tanh(x);check(g.get(y).length==0);bool e=false;auto n=g.size();try{g.sum(y);}catch(...){e=true;}check(e&&g.size()==n);}
 check(Memory::live==baseline);std::cout<<"5 online scenarios passed; finite difference max tolerance 1e-10; no Storage leak\n";
}
