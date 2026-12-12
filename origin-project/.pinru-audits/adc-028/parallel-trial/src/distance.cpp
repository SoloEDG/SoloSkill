#include "kernel.hpp"
#include <stdexcept>
namespace adc {
double distance(std::span<const float>a,std::span<const float>b){if(a.size()!=b.size())throw std::invalid_argument("dimension");double s=0;for(size_t j=0;j<a.size();++j){double d=double(a[j])-double(b[j]);s+=d*d;}return s;}
}
