#include "nnls/solver.hpp"
#include <iostream>
int main(){nnls::Graph a;a.add_variable(1,0);a.add_factor({10,nnls::Kind::Prior,{1},0,2,1});nnls::StructureCache c;c.get(a);nnls::Graph b;b.add_variable(2,0);b.add_factor({20,nnls::Kind::Prior,{2},0,3,1});a=b;bool cold=true,warm=true;try{nnls::linearize(a,c.get(a));}catch(...){warm=false;}try{nnls::linearize(a,nnls::analyze(a));}catch(...){cold=false;}std::cout<<"{\"same_address_replacement_warm_ok\":"<<warm<<",\"cold_ok\":"<<cold<<",\"builds\":"<<c.builds<<"}\n";}
