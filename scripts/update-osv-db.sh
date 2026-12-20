#!/usr/bin/env bash
# Actualiza las bases de datos offline de osv-scanner (npm y PyPI) en $AGY_OSV_CACHE.
set -euo pipefail
CACHE_DIR="${AGY_OSV_CACHE:-$HOME/.antigravity-ops/cache}"
TMP_SEED="$(mktemp -d)"
trap 'rm -rf "$TMP_SEED"' EXIT
printf 'requests==2.32.3\n' > "$TMP_SEED/requirements.txt"
cat > "$TMP_SEED/package-lock.json" <<'EOF'
{"name":"osv-seed","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"osv-seed","version":"1.0.0"},"node_modules/lodash":{"version":"4.17.21"}}}
EOF
mkdir -p "$CACHE_DIR"
XDG_CACHE_HOME="$CACHE_DIR" osv-scanner scan source --offline-vulnerabilities --download-offline-databases -r "$TMP_SEED" > /dev/null || true
echo "OSV offline DB actualizada en $CACHE_DIR/osv-scalibr/"
ls -lh "$CACHE_DIR/osv-scalibr/"*/all.zip
