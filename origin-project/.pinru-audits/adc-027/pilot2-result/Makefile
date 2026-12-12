CXX ?= clang++
CXXFLAGS ?= -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wpedantic
.PHONY: all check sanitize clean
all: build/demo build/tests
build:
	mkdir -p build
build/demo: src/main.cpp src/backward.cpp $(wildcard include/ad/*.hpp) | build
	$(CXX) $(CXXFLAGS) -Iinclude src/main.cpp src/backward.cpp -o $@
build/tests: tests/test.cpp src/backward.cpp $(wildcard include/ad/*.hpp) | build
	$(CXX) $(CXXFLAGS) -Iinclude tests/test.cpp src/backward.cpp -o $@
check: all
	./build/tests
	./build/demo
sanitize:
	$(MAKE) clean
	$(MAKE) check CXXFLAGS='-std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer'
clean:
	rm -rf build
build/bench: tools/bench.cpp src/backward.cpp $(wildcard include/ad/*.hpp) | build
	$(CXX) $(CXXFLAGS) -Iinclude tools/bench.cpp src/backward.cpp -o $@
bench: build/bench
	./build/bench
	./build/bench recompute
build/vjp_tests: tests/vjp.cpp src/backward.cpp $(wildcard include/ad/*.hpp) | build
	$(CXX) $(CXXFLAGS) -Iinclude tests/vjp.cpp src/backward.cpp -o $@
build/vjp_bench: tools/vjp_bench.cpp src/backward.cpp $(wildcard include/ad/*.hpp) | build
	$(CXX) $(CXXFLAGS) -Iinclude tools/vjp_bench.cpp src/backward.cpp -o $@
vjp-check: build/vjp_tests
	./build/vjp_tests
vjp-bench: build/vjp_bench
	./build/vjp_bench
