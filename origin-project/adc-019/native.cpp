#include <cmath>
#include <vector>
extern "C" int factor(int n,const double* a,const double* h,double* mean,double* covariance,double* logdet){
 if(n<1)return -1;
 std::vector<double> l(n*n,0),v(n),x(n);
 for(int i=0;i<n;++i)for(int j=0;j<n;++j)
  if(!std::isfinite(a[i*n+j])||std::abs(a[i*n+j]-a[j*n+i])>1e-12*(1+std::abs(a[i*n+j])))return -1;
 *logdet=0;
 for(int i=0;i<n;++i){
  if(!std::isfinite(h[i]))return -1;
  for(int j=0;j<=i;++j){
   long double sum=a[i*n+j];
   for(int k=0;k<j;++k)sum-=(long double)l[i*n+k]*l[j*n+k];
   if(i==j){if(!(sum>0))return -2;l[i*n+j]=std::sqrt(sum);*logdet+=2*std::log(l[i*n+j]);}
   else l[i*n+j]=sum/l[j*n+j];
   if(!std::isfinite(l[i*n+j]))return -3;
  }
 }
 for(int col=-1;col<n;++col){
  for(int i=0;i<n;++i){
   long double sum=col<0?h[i]:(col==i?1:0);
   for(int j=0;j<i;++j)sum-=(long double)l[i*n+j]*v[j];
   v[i]=sum/l[i*n+i];
  }
  for(int i=n-1;i>=0;--i){
   long double sum=v[i];
   for(int j=i+1;j<n;++j)sum-=(long double)l[j*n+i]*x[j];
   x[i]=sum/l[i*n+i];
   if(!std::isfinite(x[i]))return -3;
  }
  for(int i=0;i<n;++i){if(col<0)mean[i]=x[i];else covariance[i*n+col]=x[i];}
 }
 return 0;
}
