#!/usr/bin/env bash
# validate.sh — Run from inside a Figma plugin folder. Exits non-zero on any failure.
#
# Steps:
#   1. Manifest sanity (file exists, parses, required fields, paths resolve)
#   2. npx tsc --noEmit  (type check)
#   3. npx eslint .       (Figma plugin lint rules)
#   4. Build (npx tsc OR npm run build for esbuild)
#
# Usage:
#   bash validate.sh
#
# If npm/npx aren't available (e.g. running inside a sandbox without Node),
# the script does step 1 only and prints instructions for the rest.

set -u
fail=0

red()    { printf "\033[31m%s\033[0m\n" "$*"; }
green()  { printf "\033[32m%s\033[0m\n" "$*"; }
yellow() { printf "\033[33m%s\033[0m\n" "$*"; }
bold()   { printf "\033[1m%s\033[0m\n" "$*"; }

bold "Step 1: manifest sanity"

if [ ! -f manifest.json ]; then
  red  "  ✗ manifest.json not found. Run from the plugin folder."
  exit 1
fi

# Parse JSON. Prefer python3, fall back to node, fall back to a crude grep.
parse_field() {
  local field="$1"
  if command -v python3 >/dev/null 2>&1; then
    python3 -c "import json,sys; d=json.load(open('manifest.json')); v=d.get('$field'); print('' if v is None else (v if isinstance(v,str) else json.dumps(v)))"
  elif command -v node >/dev/null 2>&1; then
    node -e "const d=require('./manifest.json'); const v=d['$field']; process.stdout.write(v==null?'':(typeof v==='string'?v:JSON.stringify(v)))"
  else
    grep -o "\"$field\"[[:space:]]*:[[:space:]]*\"[^\"]*\"" manifest.json | sed -E "s/.*:[[:space:]]*\"([^\"]*)\".*/\1/" | head -1
  fi
}

NAME=$(parse_field name)
API=$(parse_field api)
MAIN=$(parse_field main)
UI=$(parse_field ui)
EDITOR_TYPE=$(parse_field editorType)

if [ -z "$NAME" ];        then red "  ✗ manifest.json missing 'name'"; fail=1; fi
if [ "$API" != "1.0.0" ]; then red "  ✗ manifest.json 'api' must be \"1.0.0\" (got: $API)"; fail=1; fi
if [ -z "$MAIN" ];        then red "  ✗ manifest.json missing 'main'"; fail=1; fi
if [ -z "$EDITOR_TYPE" ]; then red "  ✗ manifest.json missing 'editorType' (must be an array)"; fail=1; fi

# editorType must be an array
case "$EDITOR_TYPE" in
  '['*']') ;;
  '') ;;
  *) red "  ✗ manifest.json 'editorType' must be an array, got: $EDITOR_TYPE"; fail=1 ;;
esac

# main must be .js
case "$MAIN" in
  *.js) ;;
  '') ;;
  *) red "  ✗ manifest.json 'main' must point to a .js file (got: $MAIN). Did you point at the TypeScript source?"; fail=1 ;;
esac

# ui (if present) must be .html
if [ -n "$UI" ]; then
  case "$UI" in
    *.html) ;;
    *) red "  ✗ manifest.json 'ui' must point to a .html file (got: $UI)"; fail=1 ;;
  esac
fi

if [ $fail -eq 0 ]; then
  green "  ✓ manifest fields OK"
  if [ -n "$MAIN" ] && [ ! -f "$MAIN" ]; then
    yellow "  ! manifest 'main' = $MAIN does not exist on disk yet (will be created by build)"
  fi
  if [ -n "$UI" ] && [ ! -f "$UI" ]; then
    yellow "  ! manifest 'ui' = $UI does not exist on disk yet (will be created by build)"
  fi
fi

# Steps 2-4 require npx
if ! command -v npx >/dev/null 2>&1; then
  yellow ""
  yellow "npm/npx not available in this environment. Skipping type check, lint, and build."
  yellow "Please run these manually after extracting:"
  yellow "  npm install"
  yellow "  npx tsc --noEmit"
  yellow "  npx eslint ."
  yellow "  npx tsc        # or: npm run build  (for esbuild projects)"
  exit $fail
fi

if [ ! -d node_modules ]; then
  bold ""
  bold "node_modules missing — running npm install"
  if ! npm install; then
    red "  ✗ npm install failed"
    exit 1
  fi
fi

bold ""
bold "Step 2: type check (tsc --noEmit)"
if npx --no-install tsc --noEmit; then
  green "  ✓ type check passed"
else
  red "  ✗ type check failed"
  fail=1
fi

bold ""
bold "Step 3: lint (eslint .)"
if npx --no-install eslint .; then
  green "  ✓ lint passed"
else
  red "  ✗ lint failed"
  fail=1
fi

bold ""
bold "Step 4: build"
if [ -f esbuild.config.mjs ]; then
  if npm run build; then
    green "  ✓ build passed"
  else
    red "  ✗ build failed"
    fail=1
  fi
else
  if npx --no-install tsc; then
    green "  ✓ build passed"
  else
    red "  ✗ build failed"
    fail=1
  fi
fi

# Re-check that compiled outputs now exist
if [ -n "$MAIN" ] && [ ! -f "$MAIN" ]; then
  red "  ✗ manifest 'main' = $MAIN still missing after build"
  fail=1
fi
if [ -n "$UI" ] && [ ! -f "$UI" ]; then
  red "  ✗ manifest 'ui' = $UI still missing after build"
  fail=1
fi

bold ""
if [ $fail -eq 0 ]; then
  green "All checks passed. Plugin is ready to import into Figma desktop."
  echo "  Plugins → Development → Import plugin from manifest… → manifest.json"
else
  red "Validation failed. Fix the above before handing off."
fi

exit $fail
