all: build/libgaussian.dylib
build/libgaussian.dylib: native.cpp
	mkdir -p build
	c++ -O3 -std=c++20 -Wall -Wextra -Werror -fPIC -shared native.cpp -o $@
check: all
	python3 -m unittest discover -s tests -v
