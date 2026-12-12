#pragma once
#include <vector>
#include <memory>
#include <cstddef>
#include <stdexcept>
namespace ad {
struct Memory {inline static size_t live=0,peak=0,allocations=0;static void reset_peak(){peak=live;allocations=0;}};
struct Storage {
 std::vector<double> data;size_t version=0;
 explicit Storage(std::vector<double> v):data(std::move(v)){Memory::live+=data.size()*8;Memory::peak=std::max(Memory::peak,Memory::live);++Memory::allocations;}
 ~Storage(){Memory::live-=data.size()*8;}
 Storage(const Storage&)=delete;Storage& operator=(const Storage&)=delete;
};
}
