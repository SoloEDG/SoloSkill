#define main frozen_baseline_main
#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/bench.mm"
#undef main
#include <chrono>
#include <iomanip>

int main(){@autoreleasepool{try{
 MetalContext ctx;std::cout<<std::setprecision(10);
 Input common({1,64,32});
 for(size_t rows:std::vector<size_t>{1,2,4,8,16,32}){
  Input x({rows,64,32});x.b=common.b;x.bias=common.bias;
  for(size_t r=0;r<rows;++r)for(size_t k=0;k<64;++k)x.a[r*64+k]=float(int((r*17+k*13)%101)-50)/50.f;
  auto ref=reference(x);Gpu gpu(ctx,x,true);
  for(int i=0;i<3;++i)gpu.run();
  std::vector<double> wall,device;double err=0;
  for(int i=0;i<11;++i){auto t=std::chrono::steady_clock::now();double g=gpu.run();
   wall.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());device.push_back(g);
   for(size_t p=0;p<ref.size();++p)err=std::max(err,std::abs(double(gpu.out[p])-ref[p])/(1+std::abs(ref[p])));
  }
  std::sort(wall.begin(),wall.end());std::sort(device.begin(),device.end());
  std::cout<<"{\"goal\":\"G8\",\"rows\":"<<rows<<",\"wallMedianMs\":"<<wall[5]<<",\"gpuMedianMs\":"<<device[5]<<",\"maxScaledError\":"<<err<<",\"logicalBytes\":"<<x.bytes()+rows*32*4<<"}\n";
 }
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}}
