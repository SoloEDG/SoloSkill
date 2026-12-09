#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/kernels.hpp"
#include <iomanip>
#include <iostream>

int main(int argc,char**argv) {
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
  Cpu p(x,true),q(y,true),w(wide,true);
  auto separate=[&](){p.execute();q.execute();};
  auto joined=[&](){w.execute();};
  separate();joined();double err=0,checksum=0;
  for(size_t m=0;m<s1.m;++m){
    for(size_t n=0;n<s1.n;++n){auto a=p.out[m*s1.n+n],b=w.out[m*wide.s.n+n];err=std::max(err,std::abs(double(a)-b));checksum+=b;}
    for(size_t n=0;n<s2.n;++n){auto a=q.out[m*s2.n+n],b=w.out[m*wide.s.n+s1.n+n];err=std::max(err,std::abs(double(a)-b));checksum+=b;}
  }
  auto measure=[&](auto fn){for(int j=0;j<3;++j)fn();std::vector<double> v;for(int j=0;j<11;++j){
    size_t iterations=1;double ms;do{auto t=std::chrono::steady_clock::now();for(size_t i=0;i<iterations;++i)fn();ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();if(ms<0.1)iterations*=2;}while(ms<0.1);v.push_back(ms/iterations);}std::sort(v.begin(),v.end());return v[5];};
  double serial=measure(separate),grouped=measure(joined);
  size_t serialBytes=(x.a.size()+x.b.size()+x.bias.size()+p.out.size()+y.b.size()+y.bias.size()+q.out.size())*4;
  size_t wideBytes=(wide.a.size()+wide.b.size()+wide.bias.size()+w.out.size())*4;
  std::cout<<std::setprecision(10)<<"{\"goal\":\"G9\",\"round\":"<<round<<",\"shape1\":["<<s1.m<<','<<s1.k<<','<<s1.n<<"],\"shape2\":["<<s2.m<<','<<s2.k<<','<<s2.n<<"],\"separateMedianMs\":"<<serial<<",\"wideMedianMs\":"<<grouped<<",\"maxAbsBetweenStrategies\":"<<err<<",\"checksum\":"<<checksum<<",\"serialLogicalBytes\":"<<serialBytes<<",\"wideLogicalBytes\":"<<wideBytes<<"}\n";
  return err<1e-5?0:2;
}
