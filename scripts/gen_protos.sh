#!/usr/bin/env sh
# Generate Python gRPC stubs from /proto into core/src/sccs_core/generated.
# Generated files are NOT committed; run this (or `make protos`) after cloning.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/core/src/sccs_core/generated"
mkdir -p "$OUT"
python -m grpc_tools.protoc -I"$ROOT/proto" \
  --python_out="$OUT" --grpc_python_out="$OUT" "$ROOT"/proto/*.proto
# grpc_tools emits absolute imports; make them package-relative.
for f in "$OUT"/*_pb2_grpc.py "$OUT"/*_pb2.py; do
  sed -i 's/^import \([a-z_]*_pb2\) as/from . import \1 as/' "$f"
done
touch "$OUT/__init__.py"
echo "generated stubs in $OUT"
