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
