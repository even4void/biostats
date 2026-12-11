SRC=$(patsubst %.py,%.log,$(wildcard hand*.py))

.PHONY: all clean dist

all: dist

dist: $(SRC)

%.log: %.py
	uv run $<

clean:
	rm -rf *.log figs/*
