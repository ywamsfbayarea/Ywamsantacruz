#!/usr/bin/env bash
# Commits whatever is in audit/ to the branch the workflow runs on (used twice: after the crawl, after the screenshots).
set -u
du -sh audit 2>/dev/null; find audit -type f | wc -l
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git add audit
git commit -q -m "$1 ($(date -u +%F))" || { echo "nothing new"; exit 0; }
for i in 1 2 3 4; do
  git pull -q --rebase origin "${GITHUB_REF_NAME}" && git push -q origin "HEAD:${GITHUB_REF_NAME}" && exit 0
  sleep $((i * 5))
done
echo "::error::could not push the audit"; exit 1
