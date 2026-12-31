#!/usr/bin/env bash
# Daily run for GitHub Actions: take the database from the "data" branch,
# add today's jobs, write the CSV files for Tableau and push both back. Nothing is pushed if any step fails.
# Options such as --from-raw are passed on to run.py.
set -euo pipefail
cd "$(dirname "$0")/.."

tmp=$(mktemp -d)
work="$tmp/data"
trap 'git worktree remove --force "$work" 2>/dev/null || true; git branch -qD new-data 2>/dev/null || true; rm -rf "$tmp"' EXIT

# Exit code 2 = the branch does not exist yet. Anything else is a real error,
# and starting with an empty database then would lose the history.
code=0
git ls-remote --exit-code --heads origin refs/heads/data >/dev/null || code=$?
case $code in
  0) git fetch --quiet --depth 1 origin refs/heads/data
     git worktree add --quiet --detach "$work" FETCH_HEAD
     [ -s "$work/jobs.db" ] || { echo "The data branch has no jobs.db"; exit 1; } ;;
  2) echo "No data branch yet: starting a new database"
     git worktree add --quiet --detach "$work"
     git -C "$work" checkout --quiet --orphan new-data
     git -C "$work" rm -rfq . ;;
  *) echo "Cannot reach the repository"; exit 1 ;;
esac

python run.py --db "$work/jobs.db" "$@"
python run.py --db "$work/jobs.db" --export --out "$work/csv"
python run.py --db "$work/jobs.db" --page # site/index.html, published by the workflow

git -C "$work" add jobs.db csv
if git -C "$work" diff --cached --quiet; then
  echo "Nothing changed"
  exit 0
fi
git -C "$work" -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit --quiet -m "Jobs of $(TZ=Asia/Kolkata date +%F 2>/dev/null || date +%F)"
git -C "$work" push --quiet origin HEAD:refs/heads/data
echo "Database and CSV files saved to the data branch"
