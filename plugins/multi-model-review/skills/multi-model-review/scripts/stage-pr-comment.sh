#!/usr/bin/env bash
# Print (never run) the `gh pr comment` command that posts a review brief with
# its figures attached.
#
# Posting a review is the human's call, so this script only validates the staged
# artifacts and emits the command for you to inspect, edit, and run yourself.
set -euo pipefail

usage() {
    cat <<'USAGE'
Usage: stage-pr-comment.sh --pr <number> [--repo <host/owner/repo>] [--body <file>] [--kind png|svg]

Validates a staged review comment and prints the `gh pr comment` command that
would post it. This script never contacts GitHub and never posts.

Flags:
  --pr <number>   Pull request number to target. Required.
  --repo <repo>   Base repository, as OWNER/REPO or HOST/OWNER/REPO.
  --body <file>   Markdown body. Default: ./pr-comment.md
  --kind png|svg  Which exported figure format to attach. Default: png
  -h, --help      Show this help.

Expects the artifact layout produced by the multi-model-review skill:
  <dir>/pr-comment.md and <dir>/figures/*.png (and *.svg)

Every image the body references must exist, and every referenced file must be
under GitHub's 10 MB image limit.
USAGE
}

PR=""
REPO=""
BODY="./pr-comment.md"
KIND="png"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --pr) PR="${2:-}"; shift 2 ;;
        --repo) REPO="${2:-}"; shift 2 ;;
        --body) BODY="${2:-}"; shift 2 ;;
        --kind) KIND="${2:-}"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "unknown flag: $1" >&2; usage >&2; exit 2 ;;
    esac
done

[[ -n "$PR" ]] || { echo "error: --pr is required" >&2; usage >&2; exit 2; }
[[ "$PR" =~ ^[1-9][0-9]*$ ]] || { echo "error: --pr must be a positive number" >&2; exit 2; }
[[ -f "$BODY" ]] || { echo "error: body file not found: $BODY" >&2; exit 1; }
[[ "$KIND" == "png" || "$KIND" == "svg" ]] || { echo "error: --kind must be png or svg" >&2; exit 2; }

# GitHub caps images and GIFs at 10 MB.
MAX_BYTES=$((10 * 1024 * 1024))

mapfile -t REFS < <(grep -oE '!\[[^]]*\]\(\./figures/[^)]+\)' "$BODY" || true)
if [[ ${#REFS[@]} -eq 0 ]]; then
    echo "error: $BODY references no ./figures/ images; nothing to attach" >&2
    exit 1
fi

ARGS=()
echo "Validating ${#REFS[@]} referenced figures..." >&2
for ref in "${REFS[@]}"; do
    alt="${ref#!\[}"; alt="${alt%%\]*}"
    path="${ref##*](}"; path="${path%)}"

    if [[ "$KIND" == "svg" ]]; then
        path="${path%.png}.svg"
    fi

    if [[ ! -f "$path" ]]; then
        echo "  MISSING  $path" >&2
        echo "error: body references a figure that does not exist" >&2
        exit 1
    fi
    if [[ "$alt" == *"#"* ]]; then
        echo "error: alt text for $path contains '#', which terminates the --attach path" >&2
        exit 1
    fi

    bytes=$(wc -c <"$path" | tr -d ' ')
    if (( bytes > MAX_BYTES )); then
        echo "  TOO BIG  $path ($bytes B > $MAX_BYTES B)" >&2
        exit 1
    fi
    printf '  ok  %-56s %8s B\n' "$path" "$bytes" >&2

    ARGS+=("--attach" "${path}#${alt}")
done

echo >&2
echo "Review the command below, then run it yourself if you want it posted:" >&2
echo >&2

# Single-quote for readability, matching the form in the gh docs.
shquote() {
    printf "'%s'" "${1//\'/\'\\\'\'}"
}

printf 'gh pr comment %s \\\n  --body-file %s' "$PR" "$(shquote "$BODY")"
if [[ -n "$REPO" ]]; then
    printf ' \\\n  --repo %s' "$(shquote "$REPO")"
fi
for ((i = 0; i < ${#ARGS[@]}; i += 2)); do
    printf ' \\\n  %s %s' "${ARGS[i]}" "$(shquote "${ARGS[i + 1]}")"
done
printf '\n'
