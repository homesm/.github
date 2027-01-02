#!/bin/sh
# Checks this repository:   sh tools/check.sh
#
# 1. Every workflow, shared or template, passes actionlint (with shellcheck
#    for the scripts inside them).
# 2. Every YAML file parses.
# 3. tools/check.py: every relative link in the Markdown files resolves; the
#    workflows use only GitHub's own actions, pinned to a commit; the issue
#    forms have the shape GitHub accepts; no old name and no wrong form of the
#    project's names; no e-mail address but those at the example domains.
# 4. This script and check.py pass shellcheck and pyflakes.
# 5. The tests of what numbers a program's releases and offers them
#    (release-plan.mjs, updates.mjs).
#
# The tools run in Docker, from images pinned by version, so the check is the
# same on Windows (Git Bash), on Linux and on GitHub's runners. Only Docker
# and a POSIX shell are needed.
#
# Containers are named <prefix><step>-<process id> and removed when they end;
# CHECK_PREFIX changes the prefix on a machine that shares its Docker.
set -eu
cd "$(dirname "$0")/.."

ACTIONLINT=rhysd/actionlint:1.7.12
YQ=mikefarah/yq:4.54.3
NODE=node:24.24.0-bookworm
prefix="${CHECK_PREFIX:-pf-dotgithub-}"

if ! command -v docker >/dev/null 2>&1; then
    echo "check.sh: Docker is needed and was not found" >&2
    exit 1
fi

# The path Docker mounts: on Windows the drive form, elsewhere the usual one.
root=$(pwd -W 2>/dev/null || pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

step() { printf '\n== %s\n' "$*"; }

# in_docker <step> <docker run arguments>: runs with the repository mounted
# read-only at /repo.
in_docker() {
    name="$prefix$1-$$"
    shift
    MSYS_NO_PATHCONV=1 docker run --rm --name "$name" -v "$root:/repo:ro" -w /repo "$@"
}

workflows=$(find .github/workflows workflow-templates -type f \( -name '*.yml' -o -name '*.yaml' \) | LC_ALL=C sort)
yaml=$(find . -name .git -prune -o -type f \( -name '*.yml' -o -name '*.yaml' \) -print | sed 's|^\./||' | LC_ALL=C sort)

step "actionlint: $(echo "$workflows" | wc -l | tr -d ' ') workflows"
# shellcheck disable=SC2086  # one argument per file; no file name has a space
in_docker actionlint "$ACTIONLINT" $workflows

step "YAML: $(echo "$yaml" | wc -l | tr -d ' ') files parse"
# One JSON object, file name to content, which check.py reads.
# shellcheck disable=SC2086,SC2016
in_docker yaml "$YQ" eval-all --output-format=json --indent=0 \
    '. as $d ireduce ({}; .[$d | filename] = $d)' $yaml > "$tmp/yaml.json"

step "Links, actions, issue forms, names, addresses"
in_docker rules -i --entrypoint python3 "$ACTIONLINT" tools/check.py < "$tmp/yaml.json"

step "The check's own scripts"
in_docker shellcheck --entrypoint shellcheck "$ACTIONLINT" tools/check.sh
in_docker pyflakes --entrypoint pyflakes "$ACTIONLINT" tools/check.py

step "The tests of the releases' numbers and lists"
in_docker node "$NODE" node --test tools/release-plan.test.mjs tools/updates.test.mjs

printf '\nAll checks passed.\n'
