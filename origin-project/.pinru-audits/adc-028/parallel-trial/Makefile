CXX := clang++
FLAGS := -std=c++20 -O3 -g -Wall -Wextra -Wpedantic -ffp-contract=off -pthread -Iinclude
SOURCES := $(wildcard src/*.cpp)
.PHONY: check bench sanitize clean
build/test: $(SOURCES) include/kernel.hpp tests/test.cpp
	mkdir -p build
	$(CXX) $(FLAGS) $(SOURCES) tests/test.cpp -o $@
build/bench: $(SOURCES) include/kernel.hpp benchmarks/bench.cpp
	mkdir -p build
	$(CXX) $(FLAGS) $(SOURCES) benchmarks/bench.cpp -o $@
check: build/test
	./build/test
bench: build/bench
	./build/bench
sanitize:
	mkdir -p build
	$(CXX) $(FLAGS) -O1 -fsanitize=address,undefined $(SOURCES) tests/test.cpp -o build/sanitize
	./build/sanitize
clean:
	rm -rf build
