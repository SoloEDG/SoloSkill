#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/kernels.hpp"
#include <iomanip>
#include <iostream>

int main(int argc,char**argv){
 int round=argc>1?std::stoi(argv[1]):1;
 const size_t M=round==3?256:128,K=128,N=128,R=round==2?32:4,adapters=round==1?1:(round==2?16:64);
 Input x({M,K,N});std::vector<std::vector<float>> u(adapters,std::vector<float>(K*R)),v(adapters,std::vector<float>(R*N)),dense(adapters,std::vector<float>(K*N));
 for(size_t a=0;a<adapters;++a){
  for(size_t i=0;i<u[a].size();++i)u[a][i]=float(int((i*7+a*11)%31)-15)/200.f;
  for(size_t i=0;i<v[a].size();++i)v[a][i]=float(int((i*13+a*5)%37)-18)/200.f;
  for(size_t k=0;k<K;++k)for(size_t n=0;n<N;++n){float z=x.b[k*N+n];for(size_t r=0;r<R;++r)z+=u[a][k*R+r]*v[a][r*N+n];dense[a][k*N+n]=z;}
 }
 std::vector<float> fact(M*N),pre(M*N);
 auto factorized=[&](){
  for(size_t m=0;m<M;++m){size_t a=m%adapters;std::vector<float> hidden(R);
   for(size_t k=0;k<K;++k){float av=x.a[m*K+k];for(size_t r=0;r<R;++r)hidden[r]+=av*u[a][k*R+r];}
   for(size_t n=0;n<N;++n){float z=x.bias[n];for(size_t k=0;k<K;++k)z+=x.a[m*K+k]*x.b[k*N+n];for(size_t r=0;r<R;++r)z+=hidden[r]*v[a][r*N+n];fact[m*N+n]=std::max(0.f,z);}
  }
 };
 auto precomposed=[&](){
  for(size_t m=0;m<M;++m){size_t a=m%adapters;for(size_t n=0;n<N;++n){float z=x.bias[n];for(size_t k=0;k<K;++k)z+=x.a[m*K+k]*dense[a][k*N+n];pre[m*N+n]=std::max(0.f,z);}}
 };
 auto measure=[&](auto fn){for(int j=0;j<3;++j)fn();std::vector<double> v;for(int j=0;j<11;++j){auto t=std::chrono::steady_clock::now();fn();v.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());}std::sort(v.begin(),v.end());return v[5];};
 double ftime=measure(factorized),ptime=measure(precomposed);factorized();precomposed();double err=0;
 for(size_t i=0;i<fact.size();++i)err=std::max(err,std::abs(double(fact[i])-pre[i])/(1+std::abs(pre[i])));
 std::cout<<std::setprecision(10)<<"{\"goal\":\"G10\",\"round\":"<<round<<",\"M\":"<<M<<",\"K\":"<<K<<",\"N\":"<<N<<",\"rank\":"<<R<<",\"adapters\":"<<adapters<<",\"factorizedMedianMs\":"<<ftime<<",\"precomposedMedianMs\":"<<ptime<<",\"maxScaledBetweenStrategies\":"<<err<<",\"precomposedCacheBytes\":"<<adapters*K*N*4<<",\"factorBytes\":"<<adapters*(K*R+R*N)*4<<"}\n";
 return err<1e-4?0:2;
}
