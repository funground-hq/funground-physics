#!/usr/bin/env bash
# FP-70 (FP-ADR-0030): publish the built site (tools/build_site.py, checked by tools/check_site.mjs) as the single
# commit of the gh-pages branch. The branch holds build output only, so it is replaced, not appended to.
#   tools/publish_site.sh [REMOTE]        default remote: origin
# GitHub Pages serves the branch (Settings → Pages: deploy from gh-pages, / (root)), a minute or so later.
set -euo pipefail
cd "$(dirname "$0")/.."
remote="${1:-origin}"
[[ -f _site/index.html ]] || { echo "no _site: run tools/build_site.py first" >&2; exit 2; }
url="$(git remote get-url "$remote")"
commit="$(git rev-parse --short HEAD)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cp -a _site/. "$work/"
git -C "$work" init -q -b gh-pages
git -C "$work" add -A
git -C "$work" -c user.name="${SITE_AUTHOR_NAME:-samir-joshi}" \
               -c user.email="${SITE_AUTHOR_EMAIL:-samir-joshi@users.noreply.github.com}" \
    commit -q -m "The browser demo, built from $commit (tools/build_site.py)"
git -C "$work" push -q --force "$url" gh-pages
echo "published $commit to $remote gh-pages"
