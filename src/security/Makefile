# Track C cryptographic reference validation (portable C, C99).
CC      ?= cc
CFLAGS  ?= -std=c99 -O2 -Wall -Wextra -Werror -Iinclude
BUILD   := build
BIN     := $(BUILD)/tetra_sec_validate
SRCS    := aes128.c ksg_iface.c property_models.c main_validate.c
OBJS    := $(addprefix $(BUILD)/,$(SRCS:.c=.o))

.PHONY: all test clean
all: $(BIN)

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/%.o: %.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BIN): $(OBJS)
	$(CC) $(CFLAGS) $^ -o $@

# Build and run the validation harness; non-zero exit on any failed check.
test: $(BIN)
	./$(BIN)

clean:
	rm -rf $(BUILD)
