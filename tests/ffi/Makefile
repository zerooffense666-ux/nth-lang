# Makefile for NTH Host C Shared-Library FFI Fixture
CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -fPIC
LDFLAGS ?= -shared -lm

TARGET = libc_test_lib.so
CHALLENGER_TARGET = challenger_oracle.so
SRC = libc_test_lib.c
CHALLENGER_SRC = challenger_oracle.c

all: $(TARGET) $(CHALLENGER_TARGET)

$(TARGET): $(SRC)
	$(CC) $(CFLAGS) $(LDFLAGS) $< -o $@

$(CHALLENGER_TARGET): $(CHALLENGER_SRC)
	$(CC) $(CFLAGS) $(LDFLAGS) $< -o $@

clean:
	rm -f $(TARGET) $(CHALLENGER_TARGET)

.PHONY: all clean
