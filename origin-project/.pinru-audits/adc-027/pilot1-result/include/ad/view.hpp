#pragma once
#include "storage.hpp"
#include <limits>
namespace ad {
struct Tensor {
 std::shared_ptr<Storage> owner;size_t offset=0,length=0,stride=1;
 double at(size_t i)const{if(i>=length)throw std::out_of_range("tensor index");return owner->data.at(offset+i*stride);}
 std::vector<double> values()const{std::vector<double> v;v.reserve(length);for(size_t i=0;i<length;++i)v.push_back(at(i));return v;}
 static Tensor from(std::vector<double> v){auto n=v.size();return {std::make_shared<Storage>(std::move(v)),0,n,1};}
 Tensor slice(size_t start,size_t n,size_t step)const{
  if(start>length || (n && (start>=length || (step && n-1>(length-1-start)/step))))throw std::invalid_argument("view range");
  if(step && stride>std::numeric_limits<size_t>::max()/step)throw std::overflow_error("view stride");
  return {owner,offset+start*stride,n,stride*step};
 }
 void assign(const std::vector<double>& v){
  if(v.size()!=length || (length>1&&stride==0))throw std::invalid_argument("overlapping write or size");
  for(size_t i=0;i<length;++i)owner->data.at(offset+i*stride)=v[i];
  ++owner->version;
 }
};
}
