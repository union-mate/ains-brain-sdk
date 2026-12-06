#!/bin/sh
# Regenerates ains_brain_api/ (the generated client under the ains_brain wrapper) from ../../openapi/v1.json
# with the pinned openapi-python-client (codegen-requirements.txt), in its own virtualenv. Needs Python 3.11+
# and, the first time, the network.
set -e
cd "$(dirname "$0")"
V=.codegen-venv
if [ ! -x "$V/bin/openapi-python-client" ]; then
  python3 -m venv "$V"
  "$V/bin/pip" install -q --require-virtualenv -r codegen-requirements.txt
fi
# ruff (a dependency of the generator) formats the output; the post hooks find it on PATH
PATH="$PWD/$V/bin:$PATH" "$V/bin/openapi-python-client" generate --path ../../openapi/v1.json --meta none \
  --output-path ains_brain_api --config codegen.yaml --overwrite --fail-on-warning
