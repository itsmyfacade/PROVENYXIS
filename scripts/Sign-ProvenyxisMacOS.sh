#!/usr/bin/env bash
set -euo pipefail

APP_PATH="${1:?usage: Sign-ProvenyxisMacOS.sh APP_PATH DEVELOPER_ID ARCHIVE_PATH NOTARY_PROFILE EVIDENCE_PATH VERSION SOURCE_COMMIT}"
DEVELOPER_ID="${2:?missing Developer ID identity}"
ARCHIVE_PATH="${3:?notarization must submit a signed archive, not an unwrapped app}"
NOTARY_PROFILE="${4:?missing notarytool keychain profile}"
EVIDENCE_PATH="${5:?missing evidence path}"
VERSION="${6:?missing release version}"
SOURCE_COMMIT="${7:?missing source commit}"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "macOS signing requires Darwin." >&2
  exit 2
fi
test -d "$APP_PATH/Contents" || { echo "invalid app bundle" >&2; exit 2; }
test -f "$APP_PATH/Contents/MacOS/PROVENYXIS" || { echo "missing canonical executable" >&2; exit 2; }
codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID" "$APP_PATH/Contents/MacOS/PROVENYXIS"
while IFS= read -r nested; do
  codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID" "$nested"
done < <(find "$APP_PATH/Contents" -type f ( -perm -111 -o -name '*.dylib' ) ! -path "$APP_PATH/Contents/MacOS/PROVENYXIS" -print | sort -r)
codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID" "$APP_PATH"
codesign --verify --deep --strict --verbose=2 "$APP_PATH"
codesign --display --verbose=4 "$APP_PATH" 2>&1 | grep -q "Identifier=PROVENYXIS"
ditto -c -k --sequesterRsrc --keepParent "$APP_PATH" "$ARCHIVE_PATH"
xcrun notarytool submit "$ARCHIVE_PATH" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$APP_PATH"
xcrun stapler validate "$APP_PATH"
spctl --assess --type execute --verbose=4 "$APP_PATH"
size="$(stat -f '%z' "$ARCHIVE_PATH")"
digest="$(shasum -a 256 "$ARCHIVE_PATH" | awk '{print $1}')"
python3 - "$EVIDENCE_PATH" "$VERSION" "$SOURCE_COMMIT" "$digest" "$size" <<'PY'
import json, sys
from datetime import datetime, timezone
path, version, commit, digest, size = sys.argv[1:]
json.dump({"evidence_id":"macos-notarization-"+digest[:16],"verified_at":datetime.now(timezone.utc).isoformat(),"product":"PROVENYXIS","version":version,"platform":"macos","architecture":"arm64","source_commit":commit,"artifact_sha256":digest,"artifact_size":int(size),"codesign_valid":True,"notarization_status":"Accepted","stapled_ticket":True,"gatekeeper_status":"accepted"}, open(path,"w",encoding="utf-8"), indent=2)
PY
echo "VERIFIED: Developer ID signing, notarization, stapling and Gatekeeper assessment"
