#!/usr/bin/env bash
# Actualiza las bases de datos offline de osv-scanner (npm, PyPI y Maven) en $AGY_OSV_CACHE (o ~/.cache).
set -euo pipefail
CACHE_DIR="${AGY_OSV_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}}"
TMP_SEED="$(mktemp -d)"
trap 'rm -rf "$TMP_SEED"' EXIT
printf 'requests==2.32.3\n' > "$TMP_SEED/requirements.txt"
cat > "$TMP_SEED/package-lock.json" <<'EOF'
{"name":"osv-seed","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"osv-seed","version":"1.0.0"},"node_modules/lodash":{"version":"4.17.21"}}}
EOF
cat > "$TMP_SEED/pom.xml" <<'EOF'
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>local</groupId>
  <artifactId>osv-seed</artifactId>
  <version>1.0.0</version>
  <dependencies>
    <dependency>
      <groupId>org.apache.commons</groupId>
      <artifactId>commons-lang3</artifactId>
      <version>3.17.0</version>
    </dependency>
  </dependencies>
</project>
EOF
mkdir -p "$CACHE_DIR"
XDG_CACHE_HOME="$CACHE_DIR" osv-scanner scan source --offline-vulnerabilities --download-offline-databases -r "$TMP_SEED" > /dev/null || true
echo "OSV offline DB actualizada en $CACHE_DIR/osv-scalibr/"
ls -lh "$CACHE_DIR/osv-scalibr/"*/all.zip
