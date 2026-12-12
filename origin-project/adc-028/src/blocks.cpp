#include "kernel.hpp"
namespace adc {
std::atomic<size_t> Block::live_bytes{0};
Block::Block(std::vector<float> v):values(std::move(v)){live_bytes+=values.capacity()*sizeof(float);}
Block::~Block(){live_bytes-=values.capacity()*sizeof(float);}
}
