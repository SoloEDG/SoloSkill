CXX ?= c++
CXXFLAGS ?= -std=c++20 -O3 -Wall -Wextra -Wpedantic
PYTHON ?= python3
BINARY := build/feedback-native

.PHONY: check bench bench-archive sanitize clean

$(BINARY): native/main.cpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) native/main.cpp -o $@

check: $(BINARY)
	$(PYTHON) -m unittest discover -s tests -v

bench: $(BINARY)
	$(PYTHON) bench.py

bench-archive:
	$(PYTHON) bench_archive.py

sanitize:
	mkdir -p build
	$(CXX) -std=c++20 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined native/main.cpp -o build/feedback-native-sanitize
	FEEDBACK_NATIVE=build/feedback-native-sanitize $(PYTHON) -m unittest discover -s tests -p test_feedback.py -v

clean:
	rm -rf build
