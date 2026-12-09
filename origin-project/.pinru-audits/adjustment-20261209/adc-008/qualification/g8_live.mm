#define main frozen_baseline_main
#include "/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008/native/bench.mm"
#undef main
#include <chrono>
#include <thread>

using Clock=std::chrono::steady_clock;
static float feature(size_t id,size_t k){return float(int((id*17+k*13)%101)-50)/50.f;}
int main(int argc,char**argv){@autoreleasepool{try{
 int batch=argc>1?std::stoi(argv[1]):1;
 if(batch<1||batch>32)throw std::runtime_error("batch 1..32");
 MetalContext ctx;auto pipe=ctx.pipeline(@"fused");Input common({1,64,32});
 auto dev=ctx.device;
 id<MTLBuffer>a=[dev newBufferWithLength:batch*64*4 options:MTLResourceStorageModeShared];
 id<MTLBuffer>b=[dev newBufferWithBytes:common.b.data() length:64*32*4 options:MTLResourceStorageModeShared];
 id<MTLBuffer>bias=[dev newBufferWithBytes:common.bias.data() length:32*4 options:MTLResourceStorageModeShared];
 id<MTLBuffer>y=[dev newBufferWithLength:batch*32*4 options:MTLResourceStorageModeShared];
 if(!a||!b||!bias||!y)throw std::runtime_error("allocation failed");
 {Input warmInput({1,64,32});Gpu warm(ctx,warmInput,true);for(int j=0;j<3;++j)warm.run();}
 std::cout<<std::setprecision(10);
 for(int trace=0;trace<2;++trace){
  std::vector<double> arrival;int count=trace==0?128:20;double step=trace==0?.025:1.0;double deadline=trace==0?1.0:.5;
  for(int j=0;j<count;++j)arrival.push_back(j*step);
  auto start=Clock::now();size_t head=0;std::vector<double> latency;std::vector<float> allOutputs(count*32);double maxError=0;int batches=0,maxUsed=0;
  while(head<arrival.size()){
   auto target=start+std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double,std::milli>(arrival[head]));
   std::this_thread::sleep_until(target);
   double now=std::chrono::duration<double,std::milli>(Clock::now()-start).count();
   size_t end=head;
   while(end<arrival.size()&&end<head+size_t(batch)&&arrival[end]<=now+1e-9)++end;
   if(end==head)end=head+1;
   int active=int(end-head);maxUsed=std::max(maxUsed,active);
   auto* in=(float*)a.contents;
   for(int r=0;r<active;++r)for(size_t k=0;k<64;++k)in[r*64+k]=feature(head+r,k);
   uint32_t dims[3]={uint32_t(active),64,32};
   auto cmd=[ctx.queue commandBuffer];auto enc=[cmd computeCommandEncoder];
   [enc setComputePipelineState:pipe];[enc setBuffer:a offset:0 atIndex:0];[enc setBuffer:b offset:0 atIndex:1];
   [enc setBuffer:bias offset:0 atIndex:2];[enc setBuffer:y offset:0 atIndex:3];
   [enc setBytes:dims length:sizeof(dims) atIndex:4];
   [enc dispatchThreads:MTLSizeMake(32,active,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
   [enc endEncoding];[cmd commit];[cmd waitUntilCompleted];
   if(cmd.status!=MTLCommandBufferStatusCompleted)throw std::runtime_error("Metal command failed");
   double done=std::chrono::duration<double,std::milli>(Clock::now()-start).count();
   auto* out=(float*)y.contents;
   for(int r=0;r<active;++r){
    size_t id=head+r;latency.push_back(done-arrival[id]);
    std::copy_n(out+r*32,32,allOutputs.begin()+id*32);
   }
   head=end;++batches;
  }
  for(int id=0;id<count;++id)for(size_t n=0;n<32;++n){double z=common.bias[n];for(size_t k=0;k<64;++k)z+=double(feature(id,k))*common.b[k*32+n];
    double expected=std::max(0.,z),e=std::abs(double(allOutputs[id*32+n])-expected)/(1+std::abs(expected));maxError=std::max(maxError,e);}
  auto sorted=latency;std::sort(sorted.begin(),sorted.end());
  std::cout<<"{\"goal\":\"G8\",\"trace\":\""<<(trace==0?"burst":"sparse")<<"\",\"maxBatch\":"<<batch<<",\"requests\":"<<count<<",\"arrivalStepMs\":"<<step<<",\"illustrativeDeadlineMs\":"<<deadline<<",\"batches\":"<<batches<<",\"maxUsedBatch\":"<<maxUsed<<",\"p95LatencyMs\":"<<sorted[size_t(.95*(sorted.size()-1))]<<",\"maxLatencyMs\":"<<sorted.back()<<",\"deadlineMisses\":"<<std::count_if(latency.begin(),latency.end(),[&](double v){return v>deadline;})<<",\"maxScaledError\":"<<maxError<<"}\n";
 }
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}}
