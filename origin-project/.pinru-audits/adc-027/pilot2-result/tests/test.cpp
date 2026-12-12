#include "ad/tape.hpp"
#include <iostream>
#include <cmath>
#include <cstdlib>
void require(bool c){if(!c)throw std::runtime_error("check failed");}
void near(double a,double b){require(std::abs(a-b)<1e-10);}
int main(){using namespace ad;size_t base=Memory::live;
 {Graph g;auto x=g.leaf({1,2,3});auto m=g.mul(x,x);auto s=g.sum(g.add(m,m));g.backward(s);near(g.grad(x)[0],4);near(g.grad(x)[2],12);g.backward(s);near(g.grad(x)[2],24);g.zero_grad();g.backward(s,false);near(g.grad(x)[2],12);bool e=false;try{g.backward(s);}catch(...){e=true;}require(e);}
 require(Memory::live==base);
 {Graph g;auto x=g.leaf({.1,.2,.3,.4});auto v=g.view(x,1,3,0);auto s=g.sum(g.mul(v,v));g.backward(s);near(g.grad(x)[1],1.2);near(g.grad(x)[0],0);bool e=false;try{g.assign(v,{1,2,3});}catch(...){e=true;}require(e);}
 {Graph g;auto x=g.leaf({.1,.2,.3,.4});auto a=g.tanh(g.view(x,0,2,2));auto s=g.sum(g.mul(a,a));g.drop_activation(a);g.backward(s);near(g.grad(x)[0],2*std::tanh(.1)*(1-std::pow(std::tanh(.1),2)));near(g.grad(x)[1],0);}
 {Graph g;auto x=g.leaf({2,3});auto s=g.sum(g.mul(x,x));g.backward(s);auto old=g.grad(x);g.assign(x,{9,9});bool e=false;try{g.backward(s);}catch(...){e=true;}require(e);require(g.grad(x)==old);}
 {Graph g;auto x=g.leaf({1});bool e=false;try{g.view(x,0,2,1);}catch(...){e=true;}require(e);}
 {Graph g;auto x=g.leaf({});auto s=g.sum(x);g.backward(s);require(g.grad(x).empty());near(g.get(s).at(0),0);}
 require(Memory::live==base);std::cout<<"6 native scenarios passed; storage returned to baseline\n";
}
