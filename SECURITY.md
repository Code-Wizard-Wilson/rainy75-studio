# Security Policy

## Official repository

The official repository for this fork is:

`https://github.com/Code-Wizard-Wilson/rainy75-studio`

The upstream firmware and reverse-engineering project is:

`https://github.com/scholzri/rainy75-zmk`

## Distribution model

This repository publishes source code. It does not publish stock firmware, vendor updater
executables, proprietary Telink libraries, personal recovery images, or GitHub tokens.
Build products should be generated locally from the documented, pinned sources.

The Rainy75 does not use a UF2 mass-storage bootloader. Instructions that claim you can
hold Escape and drag a UF2 file onto a keyboard drive do not apply to this hardware.

## Token handling

Rainy75 Studio reads `studio/.env` on the local machine. The file is ignored by Git and
must never be attached to an issue, committed, or included in diagnostics. Use a GitHub
token with the minimum permissions required for contribution-calendar reads.

## Reporting

Do not include credentials, stock firmware, or private device dumps in public reports.
Open a GitHub issue for non-sensitive bugs. For a vulnerability that would expose secrets
or permit an unsafe firmware write, contact the repository owner privately before public
disclosure.
