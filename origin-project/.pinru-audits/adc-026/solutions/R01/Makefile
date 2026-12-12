CXX ?= c++
CXXFLAGS ?= -O3 -std=c++20 -fno-fast-math -Wall -Wextra -Wpedantic
SOURCES := $(wildcard src/*.cpp)
.PHONY: check demo bench sanitize clean
build:
	mkdir -p build
build/tests: $(SOURCES) tests/tests.cpp include/nnls/solver.hpp | build
	$(CXX) $(CXXFLAGS) -Iinclude $(SOURCES) tests/tests.cpp -o $@
check: build/tests build/incremental
	./build/tests
	./build/incremental
build/demo: $(SOURCES) app.cpp include/nnls/solver.hpp | build
	$(CXX) $(CXXFLAGS) -Iinclude $(SOURCES) app.cpp -o $@
demo: build/demo
	./build/demo 8
build/bench: $(SOURCES) benchmarks/bench.cpp include/nnls/solver.hpp | build
	$(CXX) $(CXXFLAGS) -Iinclude $(SOURCES) benchmarks/bench.cpp -o $@
bench: build/bench
	./build/bench
sanitize: | build
	$(CXX) -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude $(SOURCES) tests/tests.cpp -o build/sanitize
	./build/sanitize
	$(CXX) -std=c++20 -O1 -g -fno-fast-math -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude $(SOURCES) tests/incremental.cpp -o build/sanitize-incremental
	./build/sanitize-incremental
clean:
	rm -rf build

build/incremental: $(SOURCES) tests/incremental.cpp include/nnls/solver.hpp | build
	$(CXX) $(CXXFLAGS) -Iinclude $(SOURCES) tests/incremental.cpp -o $@
.PHONY: incremental-check incremental-bench
incremental-check: build/incremental
	./build/incremental
incremental-bench: build/incremental
	./build/incremental --bench
