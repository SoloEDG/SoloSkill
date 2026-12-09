#define main frozen_baseline_main
#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/bench.mm"
#undef main
#include <chrono>
#include <numeric>

int main(int argc,char**argv) { @autoreleasepool { try {
  MetalContext ctx;
  std::vector<std::vector<Shape>> rounds{
    {{1,64,32},{2,65,17},{3,31,24},{1,127,9},{2,17,33},{4,64,8},{1,9,63},{3,65,19}},
    {{7,127,65},{1,255,31},{9,33,17},{2,129,73},{5,17,97},{1,256,11},{3,65,131},{8,31,17}}
  };
  std::cout << std::setprecision(10);
  for(size_t round=0;round<rounds.size();++round) {
    if(argc>1 && std::stoi(argv[1])!=int(round+1))continue;
    std::vector<std::unique_ptr<Input>> inputs;
    std::vector<std::unique_ptr<Gpu>> runners;
    std::vector<std::vector<double>> refs;
    size_t logical=0;
    for(auto s:rounds[round]) {
      inputs.emplace_back(std::make_unique<Input>(s));
      refs.push_back(reference(*inputs.back()));
      runners.emplace_back(std::make_unique<Gpu>(ctx,*inputs.back(),true));
      logical+=inputs.back()->bytes()+s.m*s.n*4;
    }
    auto request=[&]() {
      double gpu=0,err=0,checksum=0;
      for(size_t j=0;j<runners.size();++j) {
        gpu+=runners[j]->run();
        for(size_t p=0;p<refs[j].size();++p) {
          double e=std::abs(double(runners[j]->out[p])-refs[j][p]);
          err=std::max(err,e/(1+std::abs(refs[j][p])));
          checksum+=runners[j]->out[p];
        }
      }
      if(err>1e-4)throw std::runtime_error("numeric mismatch");
      return std::array<double,3>{gpu,err,checksum};
    };
    for(int j=0;j<3;++j)request();
    std::vector<double> wall,gpu;
    double err=0,checksum=0;
    for(int j=0;j<11;++j) {
      auto t=std::chrono::steady_clock::now();auto x=request();
      wall.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());
      gpu.push_back(x[0]);err=std::max(err,x[1]);checksum=x[2];
    }
    auto median=[](auto v){std::sort(v.begin(),v.end());return v[v.size()/2];};
    struct Buffers {id<MTLBuffer>a,b,bias,y; uint32_t dims[3];};
    std::vector<Buffers> buffers;
    auto pipeline=ctx.pipeline(@"fused");
    for(const auto& input:inputs) {
      Buffers b{};auto& x=*input;
      b.a=[ctx.device newBufferWithBytes:x.a.data() length:x.a.size()*4 options:MTLResourceStorageModeShared];
      b.b=[ctx.device newBufferWithBytes:x.b.data() length:x.b.size()*4 options:MTLResourceStorageModeShared];
      b.bias=[ctx.device newBufferWithBytes:x.bias.data() length:x.bias.size()*4 options:MTLResourceStorageModeShared];
      b.y=[ctx.device newBufferWithLength:x.s.m*x.s.n*4 options:MTLResourceStorageModeShared];
      b.dims[0]=uint32_t(x.s.m);b.dims[1]=uint32_t(x.s.k);b.dims[2]=uint32_t(x.s.n);
      if(!b.a||!b.b||!b.bias||!b.y)throw std::runtime_error("buffer allocation failed");
      buffers.push_back(b);
    }
    auto grouped=[&]() {
      auto cmd=[ctx.queue commandBuffer];
      for(const auto& b:buffers) {
        auto enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:pipeline];
        [enc setBuffer:b.a offset:0 atIndex:0];[enc setBuffer:b.b offset:0 atIndex:1];
        [enc setBuffer:b.bias offset:0 atIndex:2];[enc setBuffer:b.y offset:0 atIndex:3];
        [enc setBytes:b.dims length:sizeof(b.dims) atIndex:4];
        [enc dispatchThreads:MTLSizeMake(b.dims[2],b.dims[0],1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
        [enc endEncoding];
      }
      [cmd commit];[cmd waitUntilCompleted];
      if(cmd.status!=MTLCommandBufferStatusCompleted)throw std::runtime_error("grouped command failed");
      double err=0,checksum=0;
      for(size_t j=0;j<buffers.size();++j) {
        const auto* out=(const float*)buffers[j].y.contents;
        for(size_t p=0;p<refs[j].size();++p){
          err=std::max(err,std::abs(double(out[p])-refs[j][p])/(1+std::abs(refs[j][p])));
          checksum+=out[p];
        }
      }
      if(err>1e-4)throw std::runtime_error("grouped numeric mismatch");
      return std::array<double,3>{(cmd.GPUEndTime-cmd.GPUStartTime)*1000.,err,checksum};
    };
    for(int j=0;j<3;++j)grouped();
    std::vector<double> groupWall,groupGpu;double groupErr=0,groupChecksum=0;
    for(int j=0;j<11;++j){auto t=std::chrono::steady_clock::now();auto x=grouped();
      groupWall.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());
      groupGpu.push_back(x[0]);groupErr=std::max(groupErr,x[1]);groupChecksum=x[2];}
    rusage usage;getrusage(RUSAGE_SELF,&usage);
    std::cout<<"{\"goal\":\"G1\",\"round\":"<<round+1<<",\"matrices\":"<<runners.size()<<",\"serialWallMedianMs\":"<<median(wall)<<",\"serialGpuMedianMs\":"<<median(gpu)<<",\"groupedWallMedianMs\":"<<median(groupWall)<<",\"groupedGpuMedianMs\":"<<median(groupGpu)<<",\"maxScaledError\":"<<std::max(err,groupErr)<<",\"serialChecksum\":"<<checksum<<",\"groupedChecksum\":"<<groupChecksum<<",\"singleStrategyLogicalBytes\":"<<logical<<",\"processPeakRssBytes\":"<<usage.ru_maxrss<<"}\n";
  }
  return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}}
