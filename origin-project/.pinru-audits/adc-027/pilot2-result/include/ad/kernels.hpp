#pragma once
#include "view.hpp"
#include <cmath>
namespace ad {
enum class Op{Leaf,View,Add,Mul,Tanh,Sum};
inline Tensor forward(Op op,const Tensor&a,const Tensor&b={}){
 std::vector<double> out;
 if(op==Op::Sum){double s=0;for(size_t i=0;i<a.length;++i)s+=a.at(i);return Tensor::from({s});}
 if((op==Op::Add||op==Op::Mul)&&a.length!=b.length)throw std::invalid_argument("shape mismatch");
 out.resize(a.length);Memory::observe(out);
 for(size_t i=0;i<a.length;++i)out[i]=op==Op::Add?a.at(i)+b.at(i):op==Op::Mul?a.at(i)*b.at(i):std::tanh(a.at(i));
 return Tensor::from(std::move(out));
}
}
