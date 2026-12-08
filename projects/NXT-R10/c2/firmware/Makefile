CXXFLAGS ?= -O2 -Wall -Wextra -Wconversion -Werror -pedantic -std=c++17
BUILD ?= /tmp/nxt-r10-c2-host
.PHONY: all test
all: $(BUILD)/nxt-host
test: $(BUILD)/nxt-test
	$(BUILD)/nxt-test
$(BUILD):
	mkdir -p "$@"
$(BUILD)/nxt-host: host.cpp display.cpp display.hpp | $(BUILD)
	$(CXX) $(CXXFLAGS) host.cpp display.cpp -o "$@"
$(BUILD)/nxt-test: test.cpp display.cpp display.hpp | $(BUILD)
	$(CXX) $(CXXFLAGS) test.cpp display.cpp -o "$@"
