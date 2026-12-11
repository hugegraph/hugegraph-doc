#!/bin/sh
set -eu

usage() {
  printf '%s\n' \
    "Usage: scripts/hugo.sh server [--all-versions | --versions <csv>] [Hugo arguments...]" \
    "       scripts/hugo.sh build [--all-versions | --versions <csv>] [Hugo arguments...]" \
    "" \
    "Without a version option only latest is rendered, which keeps previews fast." \
    "Archived versions are staged from versions.json (cached under" \
    "\${HG_DOC_STAGE_DIR:-\${XDG_CACHE_HOME:-\$HOME/.cache}/hugegraph-doc}) and" \
    "rendered with latest in one Hugo process."
}

if [ "$#" -eq 0 ]; then
  usage >&2
  exit 2
fi

mode=$1
shift
case "$mode" in
  server|build) ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_dir=$(dirname "$script_dir")
cd "$repo_dir"

# Consume the version options; every other argument goes to Hugo unchanged.
versions=
versions_given=false
expect_versions=false
for argument do
  shift
  if [ "$expect_versions" = true ]; then
    versions=$argument
    expect_versions=false
    continue
  fi
  case "$argument" in
    --all-versions) versions=all; versions_given=true ;;
    --versions) expect_versions=true; versions_given=true ;;
    --versions=*) versions=${argument#*=}; versions_given=true ;;
    *) set -- "$@" "$argument" ;;
  esac
done
# A version list needs at least one non-comma character.
if [ "$expect_versions" = true ] || {
  [ "$versions_given" = true ] && [ -z "$(printf '%s' "$versions" | tr -d ',')" ]
}; then
  printf 'scripts/hugo.sh: --versions needs a comma-separated list\n' >&2
  exit 2
fi

# Sniff the documented origin/port spellings so the generated version config
# stays aligned with the origin Hugo itself will use. Every argument is still
# forwarded to Hugo unchanged; pflag's last-wins handling resolves overrides.
port=
base_url=
previous=
for argument in "$@"; do
  case "$previous" in
    --baseURL|-b) base_url=$argument ;;
    --port|-p) port=$argument ;;
  esac
  case "$argument" in
    --baseURL=*) base_url=${argument#*=} ;;
    -b=*) base_url=${argument#-b=} ;;
    -b?*) base_url=${argument#-b} ;;
    --port=*) port=${argument#*=} ;;
    -p=*) port=${argument#-p=} ;;
    -p?*) port=${argument#-p} ;;
  esac
  previous=$argument
done

if [ -n "$base_url" ]; then
  site_origin=$base_url
elif [ -n "${HG_DOC_SITE_ORIGIN:-}" ]; then
  site_origin=$HG_DOC_SITE_ORIGIN
elif [ "$mode" = "server" ]; then
  site_origin="http://localhost:${port:-1313}/"
else
  site_origin="https://hugegraph.apache.org/"
fi
case "$site_origin" in
  http://*|https://*) ;;
  *) printf 'scripts/hugo.sh: invalid site origin: %s\n' "$site_origin" >&2; exit 2 ;;
esac

python_bin=${PYTHON_BIN:-python3}
hugo_bin=${HUGO_BIN:-hugo}
temp_dir=$(mktemp -d "${TMPDIR:-/tmp}/hugegraph-hugo.XXXXXX")
config_file=$temp_dir/version-config.json
cleanup() {
  if [ -d "$temp_dir" ]; then
    rm -f -- "$config_file" "$temp_dir/resolved.json" "$temp_dir/plan.json"
    if [ -d "$temp_dir/docs_nav_versions" ]; then
      rm -f -- "$temp_dir"/docs_nav_versions/*.json
      rmdir -- "$temp_dir/docs_nav_versions"
    fi
    rmdir -- "$temp_dir"
  fi
}
trap cleanup 0 HUP INT TERM

if [ -n "$versions" ]; then
  if [ "$versions" = all ]; then
    versions=$("$python_bin" -c 'import json; print(",".join(v["id"] for v in json.load(open("versions.json"))["versions"]))')
  fi
  case ",$versions," in
    *,latest,*) ;;
    *) versions="latest,$versions" ;;
  esac
  stage_root=${HG_DOC_STAGE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/hugegraph-doc}
  mkdir -p "$stage_root"
  "$python_bin" scripts/versioning.py prepare --local --select "$versions" \
    --output "$temp_dir/resolved.json" >/dev/null
  "$python_bin" scripts/version_cache.py plan \
    --resolved-manifest "$temp_dir/resolved.json" \
    --cache-dir "$stage_root/cache" \
    --output "$temp_dir/plan.json"
  "$python_bin" scripts/build_versions.py --stage-only \
    --resolved-manifest "$temp_dir/resolved.json" \
    --plan "$temp_dir/plan.json" \
    --cache-dir "$stage_root/cache" \
    --stages "$stage_root/stages"
fi

(
  set -- scripts/versioning.py config \
    --site-origin "$site_origin" \
    --output "$config_file"
  if [ -n "$versions" ]; then
    set -- "$@" --select "$versions" --stages "$stage_root/stages"
  fi
  if [ -n "${HG_DOC_HISTORICAL_ORIGIN:-}" ]; then
    set -- "$@" --historical-origin "$HG_DOC_HISTORICAL_ORIGIN"
  fi
  exec "$python_bin" "$@"
)

if [ "$mode" = "server" ]; then
  if [ -n "$base_url" ] || [ -n "${HG_DOC_SITE_ORIGIN:-}" ]; then
    "$hugo_bin" server \
      --renderToMemory \
      --config "hugo.yaml,$config_file" \
      --appendPort=false \
      "$@"
  else
    "$hugo_bin" server \
      --renderToMemory \
      --config "hugo.yaml,$config_file" \
      "$@"
  fi
else
  # Preserve complete diagnostics; every warning blocks the production build.
  "$python_bin" scripts/hugo_build.py "$hugo_bin" \
    --config "hugo.yaml,$config_file" \
    --cleanDestinationDir \
    --gc \
    --minify \
    --environment production \
    --printPathWarnings \
    --printI18nWarnings \
    --logLevel info \
    "$@"
fi
