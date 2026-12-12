#include "ad/tape.hpp"
#include <chrono>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <sys/resource.h>
using namespace ad;
constexpr size_t N=65536;
struct Result {double checksum=0,loss=0;std::vector<double> grad;size_t peak=0,meta=0,total=0,ext=0,gradient_peak=0;};
Result run(bool branch,size_t budget,bool direct){
 Result r;Memory::reset_peak();GradientMemory::reset_peak();
 {Graph g(budget,direct);std::vector<double>x(N);for(size_t i=0;i<N;++i)x[i]=std::sin(i*.1)*.2;
 auto leaf=g.leaf(std::move(x));auto a=leaf;for(int j=0;j<32;++j)a=g.tanh(a);
 if(branch){auto m=g.mul(a,a);a=g.add(a,m);}auto s=g.sum(a);r.loss=g.get(s).at(0);g.backward(s,false);
 r.grad.assign(g.grad(leaf).begin(),g.grad(leaf).end());for(double v:r.grad)r.checksum+=v;r.peak=g.activation_peak();r.meta=g.metadata_bytes();r.ext=g.external_bytes();r.total=Memory::peak;}
 r.gradient_peak=GradientMemory::peak;
 if(GradientMemory::live)throw std::runtime_error("gradient leak");
 if(Memory::live)throw std::runtime_error("storage leak");
 return r;
}
int main(){std::cout<<std::setprecision(17);for(bool branch:{false,true}){
 auto direct=run(branch,SIZE_MAX,true);auto saved=run(branch,SIZE_MAX,false);
 for(auto mode:{0,1,2}){size_t budget=mode==0?SIZE_MAX:mode==1?direct.peak:saved.peak;bool isdirect=mode==0;
 run(branch,budget,isdirect);std::vector<double> times;Result r;
 for(int k=0;k<5;++k){auto t=std::chrono::steady_clock::now();r=run(branch,budget,isdirect);times.push_back(std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count());}
 double error=0,analytic_error=0,analytic_loss=0;
 for(size_t i=0;i<N;++i){error=std::max(error,std::abs(r.grad[i]-saved.grad[i]));double a=std::sin(i*.1)*.2,d=1;for(int j=0;j<32;++j){a=std::tanh(a);d*=1-a*a;}if(branch){d*=1+2*a;analytic_loss+=a+a*a;}else analytic_loss+=a;analytic_error=std::max(analytic_error,std::abs(d-r.grad[i]));}
 if(analytic_error>1e-10 || std::abs(analytic_loss-r.loss)>1e-10)throw std::runtime_error("analytic reference failure");
 if(error>1e-10||std::abs(r.loss-saved.loss)>1e-10||(!isdirect&&r.peak>budget))throw std::runtime_error("benchmark correctness or budget failure");
 std::string name=std::string(branch?"branch":"chain")+"_"+std::to_string(mode);std::ofstream f("/work/"+name+"_gradient.txt");f<<std::setprecision(17);for(double v:r.grad)f<<v<<"\n";
 auto sorted=times;std::sort(sorted.begin(),sorted.end());struct rusage rss{};getrusage(RUSAGE_SELF,&rss);
 std::cout<<"{\"load\":\""<<(branch?"branch":"chain")<<"\",\"mode\":"<<mode<<",\"direct_measured_peak\":"<<direct.peak<<",\"saved_measured_peak\":"<<saved.peak<<",\"budget\":"<<budget<<",\"activation_peak\":"<<r.peak<<",\"all_storage_peak\":"<<r.total<<",\"leaf_storage\":"<<N*8<<",\"external_storage\":"<<r.ext<<",\"gradient_peak_bytes\":"<<r.gradient_peak<<",\"metadata_capacity_bytes\":"<<r.meta<<",\"rss_process_highwater_kib\":"<<rss.ru_maxrss<<",\"loss\":"<<r.loss<<",\"checksum\":"<<r.checksum<<",\"gradient_max_error\":"<<error<<",\"analytic_gradient_max_error\":"<<analytic_error<<",\"median_seconds\":"<<sorted[2]<<",\"seconds\":[";
 for(size_t i=0;i<times.size();++i){if(i)std::cout<<",";std::cout<<times[i];}std::cout<<"]}\n"<<std::flush;
 }
 }}
