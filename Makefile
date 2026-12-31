.PHONY: all demo test clean
all: build/rank
build/rank: cpp/rank.cpp
	mkdir -p build
	$(CXX) -O2 -std=c++20 -Wall -Wextra -pedantic $< -o $@
demo: all
	python3 -m schemaharbor demo
test: all
	python3 -m unittest discover -s tests -v
clean:
	rm -rf build
