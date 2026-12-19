Check one saved DOA presentation line: enterprise, type, location, media type, and base64.

![Checks](https://github.com/bde-labs/doa-rr-check/actions/workflows/checks.yml/badge.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/doa-rr-check doa-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/doa-rr-check
python3 -B -m doa_rr_check samples/clean.txt
```

For the included clean sample:

```sh
python3 -B -m doa_rr_check samples/clean.txt
```

```text
doa 0 1 1 "text/plain" 1
```

## What it checks

The input contains RDATA only: enterprise, type, location, one media character-string, and base64 data. It checks numeric bounds, string escapes, the base64 alphabet and padding, and the decoded data length. Empty data is allowed. Output normalizes numbers and shows the media string as JSON.

## Scope

The checker reads one local file offline. It does not query DNS, fetch URIs, resolve handles, inspect registries, or pack wire records. It does not interpret comments, parentheses, directives, or a leading type word. It does not check base64 spare bits or the combined wire length.

## Contributing

Run `bash check` before submitting changes. Add tests for changed behavior.
