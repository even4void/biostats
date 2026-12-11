SRC=$(patsubst %.py,%.log,$(wildcard hand*.py))

.PHONY: all clean dist

all: dist

dist: $(SRC)

%.log: %.py
	uv run $< | tee $@

clean:
	rm -rf *.log figs/*
