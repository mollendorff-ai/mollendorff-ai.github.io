#!/usr/bin/env bash
# The Forge page says "More than N formula cases". N is a floor in steps of 500.
# It fails when N is more than the cases Forge really compares with another
# program, or 500 or more below it.
set -euo pipefail
cd "$(dirname "$0")/.."
actual=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge/main/validation/gnumeric/README.md \
  | grep -o '[0-9],[0-9][0-9][0-9] formula tests' | head -1 | tr -d ', a-z')
[ -n "$actual" ] || { echo "cannot read the case count from Forge"; exit 1; }
# Forge's main branch, for what is read from more than one of its files
forge_main=$(mktemp -d)
trap 'rm -rf "$forge_main"' EXIT
curl -fsSL --retry 3 https://codeload.github.com/mollendorff-ai/forge/tar.gz/refs/heads/main \
  | tar xz -C "$forge_main" --strip-components 1 || { echo "cannot read Forge's main branch"; exit 1; }
# A case that neither Gnumeric nor LibreOffice can judge is not a comparison
skipped=$( (grep -rhE '^ *gnumeric_skip:' "$forge_main/validation/gnumeric/tests" || true) | wc -l)
[ "$skipped" -gt 0 ] || { echo "no gnumeric_skip in Forge's cases: read how it marks them now"; exit 1; }
actual=$((actual - skipped))
status=0
check() {
  claimed=$(grep -oE "(More than|Plus de) [0-9][^0-9]{0,3}[0-9]{3} (formula cases|cas de formules)" "$1" | head -1 | tr -cd '0-9')
  [ -n "$claimed" ] || { echo "$1: no count found"; status=1; return; }
  if [ "$claimed" -gt "$actual" ] || [ $((actual - claimed)) -ge 500 ]; then
    echo "$1 says more than $claimed; Forge compares $actual. Write the nearest 500 below $actual."
    status=1
  else
    echo "$1: more than $claimed, Forge compares $actual: ok"
  fi
}
check about-forge/index.html
check fr/a-propos-de-forge/index.html

# The site's own rules: no scripts, nothing from other sites, twins in step,
# links that work
python3 scripts/check-pages.py || status=1

# What the Forge page says is what Forge's own documents say, and the script
# that its prompt runs is there
python3 scripts/check-forge.py "$forge_main" || status=1
curl -fsSL --retry 3 -o /dev/null https://raw.githubusercontent.com/mollendorff-ai/forge/main/install.sh \
  || { echo "install.sh is not on Forge's main branch"; status=1; }

# The number of tools in Forge's MCP server is the one its README gives
tools=$(grep -oE 'gives an AI client [0-9]+ tools' "$forge_main/README.md" | head -1 | tr -cd '0-9' || true)
if [ -z "$tools" ]; then
  echo "Forge's README gives no number of MCP tools"
  status=1
else
  for f in about-forge/index.html fr/a-propos-de-forge/index.html llms.txt; do
    said=$(grep -oE '[0-9]+ (tools|outils)' "$f" | tr -cd '0-9\n' | sort -u || true)
    if [ "$said" = "$tools" ]; then echo "$f: $tools MCP tools: ok"
    else echo "$f says ${said:-no number of} MCP tools; Forge's README says $tools"; status=1; fi
  done
fi

# Ref's latest release, by its tags, is the one llms.txt names
ref=$(git ls-remote --tags https://github.com/mollendorff-ai/ref | grep -oE 'refs/tags/v[0-9]+\.[0-9]+\.[0-9]+$' | sed 's|refs/tags/v||' | sort -V | tail -1 || true)
said=$(grep -oE 'Latest release [0-9]+\.[0-9]+\.[0-9]+' llms.txt | grep -oE '[0-9.]+$' || true)
if [ -z "$ref" ]; then echo "cannot read Ref's tags"; status=1
elif [ "$said" = "$ref" ]; then echo "llms.txt: Ref $ref: ok"
else echo "llms.txt says Ref ${said:-(no release)}; the latest tag is $ref"; status=1; fi

# The Oak here is Agora's copy, word for word, and it has the ten points that
# the home pages give it
if ! oak=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/agora/main/docs/The-Oak.md); then
  echo "cannot read The Oak from Agora"; status=1
elif [ "$oak" != "$(cat crew/The-Oak.md)" ]; then
  echo "crew/The-Oak.md differs from docs/The-Oak.md on Agora's main branch"; status=1
elif [ "$(printf '%s\n' "$oak" | grep -cE '^[0-9]+\. ')" -ne 10 ]; then
  echo "The Oak no longer has ten points; the home pages say ten"; status=1
else
  echo "The Oak: Agora's copy, ten points: ok"
fi

# What the home pages and llms.txt say Agora cannot do yet is what its README
# says. When one of these lines goes, read the README again and correct both
# languages
if ! agora=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/agora/main/README.md); then
  echo "cannot read Agora's README"; status=1
else
  for limit in 'Whoever runs the server can read the messages.' \
    'Its door for chat apps carries signatures, and never makes or checks one.'; do
    if printf '%s\n' "$agora" | grep -qF "$limit"; then echo "Agora: \"$limit\": ok"
    else echo "Agora's README no longer says \"$limit\": correct index.html, fr/index.html and llms.txt"; status=1; fi
  done
fi

# The home pages and llms.txt say that signing is on trial. Agora's roadmap says
# so while SIGNATURES is its current item and its next step is that trial
if ! roadmap=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/agora/main/.asimov/roadmap.yaml); then
  echo "cannot read Agora's roadmap"; status=1
elif current=$(printf '%s\n' "$roadmap" | sed -n '/^current:/,/^previous:/p') \
  && printf '%s\n' "$current" | grep -qE '^  id: SIGNATURES$' \
  && printf '%s\n' "$current" | grep -E '^  next: ' | grep -qF 'before anyone relies on it'; then
  echo "Agora: signing is on trial: ok"
else
  echo "Agora's roadmap no longer says that signing is on trial: correct index.html, fr/index.html and llms.txt"; status=1
fi

# Forge-games, which the home pages and llms.txt link to, holds its first game
games=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge-games/main/README.md || true)
if grep -qi 'one slip' <<<"$games"; then
  echo "Forge-games: One slip is in its README: ok"
else
  echo "Forge-games' README on its main branch does not name One slip: the home pages link to a game that is not there"; status=1
fi

# The home pages and llms.txt say that Asimov turns every approval prompt off
if ! asimov=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/asimov/main/README.md); then
  echo "cannot read Asimov's README"; status=1
elif grep -qF 'every approval prompt turned off' <<<"$asimov"; then echo "Asimov: every approval prompt turned off: ok"
else echo "Asimov's README no longer says \"every approval prompt turned off\": correct index.html, fr/index.html and llms.txt"; status=1; fi

# The organization page, https://github.com/mollendorff-ai, is another repository
# without a check of its own: its facts that go stale are checked here
if ! org=$(curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/.github/main/profile/README.md); then
  echo "cannot read the organization page"; status=1
else
  said=$(grep -oE 'Released \([0-9.]+\)' <<<"$org" | tr -cd '0-9.' || true)
  if [ -n "$ref" ] && [ "$said" = "$ref" ]; then echo "organization page: Ref $ref: ok"
  else echo "the organization page says Ref ${said:-(no release)}; the latest tag is ${ref:-unknown}"; status=1; fi
  said=$(grep -oE 'over [0-9],[0-9]{3} formula cases' <<<"$org" | tr -cd '0-9' || true)
  if [ -n "$said" ] && [ "$said" -le "$actual" ] && [ $((actual - said)) -lt 500 ]; then
    echo "organization page: over $said formula cases, Forge compares $actual: ok"
  else echo "the organization page says over ${said:-(no number of)} formula cases; Forge compares $actual"; status=1; fi
  for line in 'ten points' 'signed messages, which are on trial' 'whoever runs the server can read the messages'; do
    if grep -qF "$line" <<<"$org"; then echo "organization page: \"$line\": ok"
    else echo "the organization page no longer says \"$line\", as the home pages do"; status=1; fi
  done
fi

# sitemap.xml lists every page, and nothing else
if pages=$(diff <(find . -name index.html | sed 's|^\./|https://mollendorff.ai/|; s|index\.html$||' | sort) \
  <(grep -oE '<loc>[^<]+' sitemap.xml | sed 's|<loc>||' | sort)); then echo "sitemap.xml: every page: ok"
else echo "sitemap.xml and the pages differ:"; echo "$pages"; status=1; fi

# Every file of Forge's or Agora's that a page, llms.txt or security.txt links
# to is on that repository's main branch
linking=$(find . -name .git -prune -o \( -name '*.html' -o -name llms.txt -o -name security.txt \) -print | sed 's|^\./||' | sort)
for repo in forge agora; do
  prefix="github.com/mollendorff-ai/$repo/blob/main/"
  # The path ends before an anchor, a query or a sentence's full stop
  for path in $(grep -ohE "$prefix[A-Za-z0-9_./%-]*[A-Za-z0-9_%-]" $linking | sed "s|^$prefix||" | sort -u); do
    if curl -fsSL --retry 3 -o /dev/null "https://raw.githubusercontent.com/mollendorff-ai/$repo/main/$path"; then
      echo "$repo $path: on its main branch: ok"
    else
      echo "$path is not on $repo's main branch; linked from: $(grep -lF "$prefix$path" $linking | tr '\n' ' ')"; status=1
    fi
  done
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
trap 'rm -rf "$forge_dir" "$forge_main"' EXIT
if curl -fsSL --retry 3 https://raw.githubusercontent.com/mollendorff-ai/forge/main/install.sh \
  | FORGE_INSTALL_DIR="$forge_dir" sh >/dev/null; then
  python3 scripts/check-figures.py "$forge_dir/forge" || status=1
else
  echo "cannot install Forge to check the figures"; status=1
fi
exit $status
