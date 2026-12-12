#include "ad/tape.hpp"
#include <iostream>
int main(){using namespace ad;
 {Graph g;auto x=g.leaf({1,2});auto old=g.sum(g.mul(x,x));g.assign(x,{3,4});try{std::cout<<"read="<<g.get(x).at(0)<<'\n';}catch(const std::exception&e){std::cout<<"new_read_rejected: "<<e.what()<<'\n';}try{g.backward(old);}catch(const std::exception&e){std::cout<<"old_backward_rejected: "<<e.what()<<'\n';}}
 {Graph g;auto x=g.leaf({1,2});auto y=g.leaf({3,4});auto a=g.sum(g.mul(x,x));auto b=g.sum(g.mul(y,y));g.backward(a,false);try{g.backward(b);}catch(const std::exception&e){std::cout<<"independent_root_rejected: "<<e.what()<<'\n';}}
 std::cout<<"storage_after_all="<<Memory::live<<'\n';}
