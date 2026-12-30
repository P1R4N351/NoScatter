# SPDX-License-Identifier: AGPL-3.0-or-later
CC ?= cc
CFLAGS_OPT = -std=c11 -O2 -Wall -Wextra -Werror -Wconversion -Wno-sign-conversion -Iinclude
CFLAGS_ASAN = -std=c11 -O1 -g -Wall -Wextra -Werror -Wconversion -Wno-sign-conversion -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude
LDFLAGS = -lm

SHARED_SRCS = src/novsa_dsp.c src/novsa_sync.c
CORE_SRCS = src/noscatter_phy.c src/noscatter_dd.c src/noscatter_sr.c
CORE_OBJS = $(CORE_SRCS:.c=.o)

.PHONY: all check p10 nm test asan clean

all: noscatter_verify noscatter_verify_asan

noscatter_verify: $(SHARED_SRCS) $(CORE_SRCS) tools/noscatter_verify.c include/noscatter.h include/novsa.h
	$(CC) $(CFLAGS_OPT) -o $@ $(SHARED_SRCS) $(CORE_SRCS) tools/noscatter_verify.c $(LDFLAGS)

noscatter_verify_asan: $(SHARED_SRCS) $(CORE_SRCS) tools/noscatter_verify.c include/noscatter.h include/novsa.h
	$(CC) $(CFLAGS_ASAN) -o $@ $(SHARED_SRCS) $(CORE_SRCS) tools/noscatter_verify.c $(LDFLAGS)

$(CORE_OBJS): %.o: %.c include/noscatter.h include/novsa.h
	$(CC) $(CFLAGS_OPT) -c -o $@ $<

p10:
	@python3 -c 'import re, sys; files=["src/noscatter_phy.c","src/noscatter_dd.c","src/noscatter_sr.c"]; lines_bad=[]; wh=0; al=0; exec("for f in files:\n t=open(f).read()\n wh+=len(re.findall(r\"\\bwhile\\s*\\(\",t))\n al+=len(re.findall(r\"\\b(malloc|calloc|realloc|free)\\s*\\(\",t))\n s=t.splitlines(); d=0; st=None\n for i,l in enumerate(s,1):\n  if d==0 and re.match(r\"^(static\\s+)?(void|int|float|double|bool)\\s+\\w+\\(\",l): st=i\n  d+=l.count(\"{\")-l.count(\"}\")\n  if st and d==0 and \"}\" in l:\n   if i-st+1>60: lines_bad.append((f,st,i,i-st+1))\n   st=None\n"); bad=len(lines_bad); print(f"P10_FN_LEN_CHECK bad={bad} while={wh} alloc={al}", lines_bad); sys.exit(1 if (bad or wh or al) else 0)'

nm: $(CORE_OBJS)
	@OUT=$$(nm $(CORE_OBJS) | awk '$$2 ~ /^[bBdDgG]$$/ {print}'); \
	CNT=$$(printf "%s" "$$OUT" | grep -c . || true); \
	echo "STATIC_DATA_BSS_COUNT $$CNT"; \
	if [ "$$CNT" -ne 0 ]; then echo "$$OUT"; exit 1; fi

test: noscatter_verify
	python3 tests/independent_scatter_ref.py ./noscatter_verify

asan: noscatter_verify_asan
	ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 python3 tests/independent_scatter_ref.py ./noscatter_verify_asan

check: p10 nm test asan

clean:
	rm -f noscatter_verify noscatter_verify_asan $(CORE_OBJS)
	rm -rf noscatter_verify_asan.dSYM tests/__pycache__

.PHONY: tx_test
tx_test:
	$(CC) -std=c11 -O1 -g -Wall -Wextra -Werror -Wpedantic -Wconversion -Wshadow -fsanitize=address,undefined -Iinclude src/softsim_gate.c src/noscatter_ta_baseline.c tests/test_tx_variant.c -lm -o /tmp/NoScatter_tx_test
	/tmp/NoScatter_tx_test
	rm -f /tmp/NoScatter_tx_test
