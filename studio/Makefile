PREFIX ?= /usr/local
all: rainy75ctl
rainy75ctl: rainy75ctl.swift
	swiftc rainy75ctl.swift -o rainy75ctl
install: rainy75ctl
	mkdir -p $(PREFIX)/bin
	cp rainy75ctl $(PREFIX)/bin/rainy75ctl
clean:
	rm -f rainy75ctl via-probe rainy75-rgb
