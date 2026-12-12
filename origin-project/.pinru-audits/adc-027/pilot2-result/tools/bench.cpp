#include "ad/tape.hpp"
#include <chrono>
#include <iostream>
#include <iomanip>
int main(int argc,char**){using namespace ad;bool drop=argc>1;std::vector<double>x(65536);for(size_t i=0;i<x.size();++i)x[i]=std::sin(i*.1)*.2;
 auto run=[&](){Graph g;auto a=g.leaf(x);std::vector<Id> ids;for(int j=0;j<32;++j){a=g.tanh(a);ids.push_back(a);}auto s=g.sum(a);if(drop)for(auto id:ids)g.drop_activation(id);g.backward(s,false);double checksum=0;for(double z:g.grad(0))checksum+=z;return checksum;};
 run();Memory::reset_peak();std::cout<<std::setprecision(17)<<"{\"drop\":"<<(drop?"true":"false")<<",\"seconds\":[";double check=0;
 for(int k=0;k<5;++k){auto start=std::chrono::steady_clock::now();check=run();double t=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();if(k)std::cout<<',';std::cout<<t;}
 std::cout<<"],\"checksum\":"<<check<<",\"storage_peak\":"<<Memory::peak<<",\"storage_live_after\":"<<Memory::live<<"}\n";
}
