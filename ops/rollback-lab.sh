#!/usr/bin/env bash
# Requires the local kind cluster and a successful Helm install. Never runs against a cloud cluster.
set -euo pipefail
test "$(kubectl config current-context)" = kind-zellijops || { echo "Refusing: expected kind-zellijops"; exit 1; }
helm upgrade zellijops deploy/helm/zellijops --set image.tag=local --wait --timeout 90s
before="$(helm history zellijops -o json | python -c 'import json,sys; print(json.load(sys.stdin)[-1]["revision"])')"
# A missing image is deliberate only inside this disposable cluster.
if helm upgrade zellijops deploy/helm/zellijops --set image.tag=missing-intentional-test --wait --timeout 35s; then
  echo "Expected failure did not occur"; exit 1
fi
helm rollback zellijops "$before" --wait --timeout 90s
kubectl rollout status deployment/zellijops --timeout=90s
echo "Rollback recovered the local deployment"
