#include "ad/tape.hpp"
#include <iostream>
#include <chrono>
#include <iomanip>
int main(int argc,char**argv){
 using namespace ad;size_t n=argc>1?std::stoull(argv[1]):8;bool recompute=argc>2;
 std::vector<double> input(n);for(size_t i=0;i<n;++i)input[i]=std::sin(i*.1)*.2;
 Memory::reset_peak();auto start=std::chrono::steady_clock::now();Graph g;auto x=g.leaf(input);auto v=g.view(x,0,(n+1)/2,2);auto a=g.tanh(v);auto b=g.mul(a,a);auto loss=g.sum(b);if(recompute)g.drop_activation(a);g.backward(loss);
 std::cout<<std::setprecision(17)<<"{\"loss\":"<<g.get(loss).at(0)<<",\"gradient\":[";auto grad=g.grad(x);for(size_t i=0;i<grad.size();++i){if(i)std::cout<<',';std::cout<<grad[i];}
 std::cout<<"],\"storage_peak\":"<<Memory::peak<<",\"storage_live\":"<<Memory::live<<",\"seconds\":"<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"}\n";
}
