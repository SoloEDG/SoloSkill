#define main frozen_baseline_main
#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/bench.mm"
#undef main
#include <chrono>
#include <iomanip>

int main(int argc,char**argv){@autoreleasepool{try{
 int round=argc>1?std::stoi(argv[1]):1;
 Shape s1=round==1?Shape{16,128,64}:Shape{127,65,131};
 Shape s2=round==1?Shape{16,128,96}:Shape{127,65,33};
 Input x(s1),y(s2),wide({s1.m,s1.k,s1.n+s2.n});
 y.a=x.a;wide.a=x.a;
 for(size_t k=0;k<s1.k;++k){
  std::copy_n(x.b.begin()+k*s1.n,s1.n,wide.b.begin()+k*wide.s.n);
  std::copy_n(y.b.begin()+k*s2.n,s2.n,wide.b.begin()+k*wide.s.n+s1.n);
 }
 std::copy(x.bias.begin(),x.bias.end(),wide.bias.begin());
 std::copy(y.bias.begin(),y.bias.end(),wide.bias.begin()+s1.n);
 MetalContext ctx;Gpu p(ctx,x,true),q(ctx,y,true),w(ctx,wide,true);
 auto runSerial=[&](){p.run();q.run();};auto runWide=[&](){w.run();};
 auto measure=[&](auto fn){for(int j=0;j<3;++j)fn();std::vector<double> v;for(int j=0;j<11;++j){auto t=std::chrono::steady_clock::now();fn();v.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());}std::sort(v.begin(),v.end());return v[5];};
 double serial=measure(runSerial),joined=measure(runWide);runSerial();runWide();
 double err=0,checksum=0;
 for(size_t m=0;m<s1.m;++m){for(size_t n=0;n<s1.n;++n){float v=w.out[m*wide.s.n+n];err=std::max(err,std::abs(double(v)-p.out[m*s1.n+n]));checksum+=v;}
  for(size_t n=0;n<s2.n;++n){float v=w.out[m*wide.s.n+s1.n+n];err=std::max(err,std::abs(double(v)-q.out[m*s2.n+n]));checksum+=v;}}
 std::cout<<std::setprecision(10)<<"{\"goal\":\"G9\",\"backend\":\"metal\",\"round\":"<<round<<",\"serialWallMedianMs\":"<<serial<<",\"wideWallMedianMs\":"<<joined<<",\"maxAbsBetweenStrategies\":"<<err<<",\"checksum\":"<<checksum<<"}\n";
 return err<1e-5?0:2;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}}
