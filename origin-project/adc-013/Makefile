CXX ?= c++
CXXFLAGS ?= -O3 -std=c++20 -Wall -Wextra -Werror
SOURCES = src/codec.cpp src/scalar.cpp src/bulk.cpp src/vector.cpp

build:
	mkdir -p build

build/test: $(SOURCES) tests/test.cpp | build
	$(CXX) $(CXXFLAGS) -Isrc $(SOURCES) tests/test.cpp -o $@

build/bench: $(SOURCES) src/bench.cpp | build
	$(CXX) $(CXXFLAGS) -Isrc $(SOURCES) src/bench.cpp -o $@

check: build/test
	./build/test

bench: build/bench
	./build/bench

.PHONY: build check bench
