#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/kernels.hpp"
#include <iomanip>
#include <iostream>
#include <numeric>
#include <tuple>

struct Grads {std::vector<float> da,db,dc;};
Grads backward(const Input& x,const std::vector<float>& y,const std::vector<float>& dy) {
  Grads g{{},{},{}};g.da.resize(x.a.size());g.db.resize(x.b.size());g.dc.resize(x.bias.size());
  for(size_t m=0;m<x.s.m;++m)for(size_t n=0;n<x.s.n;++n) {
    float dz=y[m*x.s.n+n]>0?dy[m*x.s.n+n]:0;
    g.dc[n]+=dz;
    for(size_t k=0;k<x.s.k;++k) {
      g.da[m*x.s.k+k]+=dz*x.b[k*x.s.n+n];
      g.db[k*x.s.n+n]+=dz*x.a[m*x.s.k+k];
    }
  }
  return g;
}
int main(int argc,char**argv){
 try {
  int round=argc>1?std::stoi(argv[1]):1;
  Shape s=round==1?Shape{4,7,5}:Shape{64,128,96};
  Input x(s);Cpu f(x,true);f.execute();
  std::vector<float> dy(s.m*s.n);
  for(size_t i=0;i<dy.size();++i)dy[i]=float(int(i%9)-4)/7.f;
  auto g=backward(x,f.out,dy);
  double maxRel=0;
  auto loss=[&](const Input& z){auto r=reference(z);double v=0;for(size_t i=0;i<r.size();++i)v+=r[i]*double(dy[i]);return v;};
  auto check=[&](std::vector<float>&v,const std::vector<float>&grad,size_t index){
    float old=v[index];double step=1e-3;v[index]=old+step;double p=loss(x);v[index]=old-step;double q=loss(x);v[index]=old;
    double fd=(p-q)/(2*step),err=std::abs(double(grad[index])-fd)/(1+std::abs(fd));maxRel=std::max(maxRel,err);
  };
  for(size_t j=0;j<std::min<size_t>(6,x.a.size());++j)check(x.a,g.da,j);
  for(size_t j=0;j<std::min<size_t>(6,x.b.size());++j)check(x.b,g.db,j);
  for(size_t j=0;j<std::min<size_t>(6,x.bias.size());++j)check(x.bias,g.dc,j);
  for(int j=0;j<3;++j)backward(x,f.out,dy);
  std::vector<double> samples;
  for(int j=0;j<11;++j){auto t=std::chrono::steady_clock::now();auto z=backward(x,f.out,dy);
    samples.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());}
  std::sort(samples.begin(),samples.end());
  size_t bytes=(x.a.size()+x.b.size()+x.bias.size()+f.out.size()+dy.size()+g.da.size()+g.db.size()+g.dc.size())*4;
  std::cout<<std::setprecision(10)<<"{\"goal\":\"G4\",\"round\":"<<round<<",\"shape\":["<<s.m<<','<<s.k<<','<<s.n<<"],\"baselineApi\":\"forward_output_only\",\"strategy\":\"reuse_forward_output_mask_and_direct_gradient_accumulation\",\"medianMs\":"<<samples[5]<<",\"maxFiniteDifferenceScaledError\":"<<maxRel<<",\"logicalLiveBytes\":"<<bytes<<",\"fullPreactivationSavedBytes\":"<<s.m*s.n*4<<"}\n";
  return maxRel<1e-3?0:2;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
}
