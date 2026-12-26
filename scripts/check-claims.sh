#!/usr/bin/env bash
# The home page says "More than N formula cases". N is a floor in steps of 500.
# It fails when N is more than Forge really has, or 500 or more below it.
set -euo pipefail
cd "$(dirname "$0")/.."
actual=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge/main/validation/gnumeric/README.md \
  | grep -o '[0-9],[0-9][0-9][0-9] formula tests' | head -1 | tr -d ', a-z')
[ -n "$actual" ] || { echo "cannot read the case count from Forge"; exit 1; }
status=0
check() {
  claimed=$(grep -oE "(More than|Plus de) [0-9][^0-9]{0,3}[0-9]{3} (formula cases|cas de formules)" "$1" | head -1 | tr -cd '0-9')
  [ -n "$claimed" ] || { echo "$1: no count found"; status=1; return; }
  if [ "$claimed" -gt "$actual" ] || [ $((actual - claimed)) -ge 500 ]; then
    echo "$1 says more than $claimed; Forge has $actual. Write the nearest 500 below $actual."
    status=1
  else
    echo "$1: more than $claimed, Forge has $actual: ok"
  fi
}
check index.html
check fr/index.html

# The install line given to an AI is the one Forge's README gives, and the
# script it runs is there
readme=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge/main/README.md)
line=$(printf '%s\n' "$readme" | grep -o 'curl -fsSL https://raw.githubusercontent.com/mollendorff-ai/forge/main/install.sh | sh -s -- --examples' | head -1 || true)
if [ -z "$line" ]; then
  echo "Forge's README gives no install.sh line"
  status=1
else
  curl -fsSL --retry 3 -o /dev/null https://raw.githubusercontent.com/mollendorff-ai/forge/main/install.sh \
    || { echo "install.sh is not on Forge's main branch"; status=1; }
  for f in index.html fr/index.html llms.txt; do
    if grep -qF "$line" "$f"; then echo "$f: install line ok"; else echo "$f: install line differs from Forge's README"; status=1; fi
  done
fi

# Every file of Forge's that a page, llms.txt or security.txt links to is on
# Forge's main branch
linking=$(find . -name .git -prune -o \( -name '*.html' -o -name llms.txt -o -name security.txt \) -print | sed 's|^\./||' | sort)
prefix='github.com/mollendorff-ai/forge/blob/main/'
# The path ends before an anchor, a query or a sentence's full stop
for path in $(grep -ohE "$prefix[A-Za-z0-9_./%-]*[A-Za-z0-9_%-]" $linking | sed "s|^$prefix||" | sort -u); do
  if curl -fsSL --retry 3 -o /dev/null "https://raw.githubusercontent.com/mollendorff-ai/forge/main/$path"; then
    echo "$path: on Forge's main branch: ok"
  else
    echo "$path is not on Forge's main branch; linked from: $(grep -lF "$prefix$path" $linking | tr '\n' ' ')"; status=1
  fi
done

# The question pages: the model each one opens in Forge Studio is, byte for
# byte, the file in Forge's examples/questions on its main branch
for page in $(find questions fr/questions -name index.html | sort); do
  python3 - "$page" <<'PY' || status=1
import base64, gzip, re, subprocess, sys
page = sys.argv[1]
html = open(page, encoding="utf-8").read()
links = set(re.findall(r'forge\.mollendorff\.ai/#name=([\w.]+)&amp;gzip=([\w-]+)', html))
bad = 0
for name, data in links:
    model = gzip.decompress(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)))
    url = "https://raw.githubusercontent.com/mollendorff-ai/forge/main/examples/questions/" + name
    try:
        # curl retries what is passing (a 429 or a 503); a missing file fails at once
        main = subprocess.run(["curl", "-fsSL", "--retry", "3", url], check=True, capture_output=True).stdout
    except Exception as e:
        print(f"{page}: {name} is not on Forge's main branch ({e})"); bad = 1; continue
    if model != main:
        print(f"{page}: the link's {name} differs from Forge's main branch"); bad = 1
if not bad:
    print(f"{page}: {len(links)} model link ok")
sys.exit(bad)
PY
done

# The figures written on the question pages are what Forge's latest release
# gives for their models
forge_dir=$(mktemp -d)
trap 'rm -rf "$forge_dir"' EXIT
if curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge/main/install.sh \
  | FORGE_INSTALL_DIR="$forge_dir" sh >/dev/null; then
  python3 scripts/check-figures.py "$forge_dir/forge" || status=1
else
  echo "cannot install Forge to check the figures"; status=1
fi
exit $status
