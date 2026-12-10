#!/usr/bin/env bash
set -euo pipefail

APP_PATH="${1:?usage: Sign-ProvenyxisMacOS.sh APP_PATH DEVELOPER_ID [NOTARY_PROFILE]}"
DEVELOPER_ID="${2:?usage: Sign-ProvenyxisMacOS.sh APP_PATH DEVELOPER_ID [NOTARY_PROFILE]}"
NOTARY_PROFILE="${3:-}"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "macOS codesign is only executable on Darwin." >&2
  exit 2
fi

# Sign nested code before the application bundle. No --deep signing is used so
# every nested executable and framework is explicitly covered by the identity.
while IFS= read -r nested; do
  codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID" "$nested"
done < <(find "$APP_PATH/Contents" -type f \( -perm -111 -o -name '*.dylib' \) -print | sort -r)
codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID" "$APP_PATH"
codesign --verify --deep --strict --verbose=2 "$APP_PATH"

if [[ -n "$NOTARY_PROFILE" ]]; then
  xcrun notarytool submit "$APP_PATH" --keychain-profile "$NOTARY_PROFILE" --wait
  xcrun stapler staple "$APP_PATH"
  xcrun stapler validate "$APP_PATH"
fi

echo 'VERIFIED: macOS signing workflow completed for the supplied identity.'
