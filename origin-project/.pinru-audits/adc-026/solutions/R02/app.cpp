#include "nnls/solver.hpp"
#include <iostream>
#include <iomanip>
#include <cstdlib>
int main(int argc,char**argv){try{int groups=argc>1?std::stoi(argv[1]):8;auto g=nnls::regression(groups);nnls::StructureCache c;auto r=nnls::optimize(g,c);std::cout<<std::setprecision(17)<<"{\"status\":\""<<r.status<<"\",\"initial_cost\":"<<r.initial_cost<<",\"final_cost\":"<<r.final_cost<<",\"accepted\":"<<r.accepted<<",\"rejected\":"<<r.rejected<<",\"linear_iterations\":"<<r.linear_iterations<<",\"gradient_inf\":"<<r.gradient_inf<<",\"predicted\":"<<r.predicted<<",\"linear_residual\":"<<r.linear_residual<<",\"linear_target\":"<<r.linear_target<<",\"linear_reason\":\""<<r.linear_reason<<"\",\"sparse_multiplies\":"<<r.sparse_multiplies<<",\"sparse_nonzeros\":"<<r.sparse_nonzeros<<",\"pattern_builds\":"<<r.pattern_builds<<",\"pattern_hits\":"<<r.pattern_hits<<"}\n";return r.status=="converged"?0:2;}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
