# Third-Party Notices

This repository contains an independently written Python implementation of the
TeleAgent daily login flow. Credentials are supplied at runtime and are not
included in the repository.

## Protocol Evidence

### opencode-teleagent-auth

- Source: `anbulang/opencode-teleagent-auth`
- Fixed commit reviewed: `7cfdbb72`
- License: MIT
- Use: portal request headers, daily task field names, claim endpoint, and
  status readback semantics were reviewed as protocol evidence.
- Local implementation: Python, requests-based, independently structured, with
  a strict status plus points-balance readback gate.

## Runtime Dependencies

- `requests` is installed from PyPI under its own license.

## Project License

The local implementation is released under the MIT License reproduced in
[`LICENSE`](LICENSE).
