CC ?= gcc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror
.PHONY: all test smoke test-functions official-baseline clean
all: axiomc
axiomc: axiomc.c
	$(CC) $(CFLAGS) -o $@ $<
smoke: axiomc
	./axiomc --policy supervisor.policy xorshift.ax xorshift
	@test "$$(./xorshift 10000 123456789)" = "3885381284"
	python3 tests_fn_large_frame.py
# Preserve the original flat test layout; each script locates axiomc using __file__.
test: smoke
	bash tests.sh
	@for script in test_casts.py tests_differential.py tests_arrays.py tests_f64.py tests_f64_arrays.py tests_multidim.py tests_functions.py tests_zero_arg.py tests_two_args.py tests_two_f64_args.py tests_mixed_args.py tests_print_bits.py tests_fn_locals.py tests_fn_mutation.py tests_fn_while.py tests_fn_if.py tests_fn_else_if.py tests_fn_break_continue.py tests_fn_early_return.py tests_fn_output.py tests_fn_block_locals.py tests_fn_explicit_blocks.py tests_fn_array_params.py tests_fn_array_mutation.py tests_fn_multidim_params.py tests_fn_large_frame.py; do echo "TEST $$script"; python3 $$script || exit 1; done

official-baseline:
	python3 official/run_polybench.py --fetch
clean:
	rm -f axiomc xorshift
