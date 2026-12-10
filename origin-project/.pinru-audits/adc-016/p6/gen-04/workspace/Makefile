CXX ?= c++
CXXFLAGS ?= -std=c++20 -O3 -Wall -Wextra -Wpedantic
PYTHON ?= python3
BINARY := build/feedback-native

.PHONY: check bench bench-sample sanitize clean

$(BINARY): native/main.cpp native/weight_tree.hpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) native/main.cpp -o $@

check: $(BINARY)
	$(PYTHON) -m unittest discover -s tests -v

bench: $(BINARY)
	$(PYTHON) bench.py

bench-sample: $(BINARY)
	$(PYTHON) bench_sample.py

sanitize:
	mkdir -p build
	$(CXX) -std=c++20 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined native/main.cpp -o build/feedback-native-sanitize
	FEEDBACK_NATIVE=build/feedback-native-sanitize $(PYTHON) -m unittest discover -s tests -v

clean:
	rm -rf build
