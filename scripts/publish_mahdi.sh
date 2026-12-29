#!/usr/bin/env bash
# Publish MAHDI AI ALMAS release asset + update.json.
# Usage: scripts/publish_mahdi.sh [apk_path] [repo_slug]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APK="${1:-$ROOT/output/mahdi-ai-almas.apk}"
REPO="${2:-m777m44/MAHDI-AI-ALMAS}"
TAG="v2.0.0-MAHDI-ALMAS"
PERMANENT_APK="https://github.com/zxcvbnm0099/MAHDI-AI-ALMAS/releases/latest/download/mahdi-ai-almas.apk"
FALLBACK_APK="https://github.com/${REPO}/releases/latest/download/mahdi-ai-almas.apk"

[ -f "$APK" ] || { echo "APK not found: $APK" >&2; exit 1; }
SIZE="$(stat -c %s "$APK")"
SHA="$(sha256sum "$APK" | awk '{print $1}')"

cat > "$ROOT/update.json" <<EOF
{
  "versionCode": 200,
  "versionName": "2.0.0-MAHDI-ALMAS",
  "appName": "MAHDI AI ALMAS",
  "apkUrl": "${PERMANENT_APK}",
  "mirrorUrls": [
    "${FALLBACK_APK}"
  ],
  "sha256": "${SHA}",
  "sizeBytes": ${SIZE},
  "changelog": [
    "MAHDI AI ALMAS edition — premium 3D cosmic launcher icon, splash and full MAHDI AI ALMAS branding",
    "Auto-Approve: master switch plus granular shell, file-edit, package-install and network toggles, safety deny-list (rm -rf /, mkfs, dd), inline ✓ status, device audit log and PRoot/CI environment flags",
    "Permanent self-hosted updater: mahdi-ai-almas.apk with update.json manifest, mirror fallback, SHA-256 verification and install progress",
    "Side-by-side package ai.mahdial keeps any existing AntiGem installation, data and settings untouched",
    "Includes server info/config loader timeout & repair fixes, provider/model ranking, multi-account vault and performance tuning"
  ],
  "force": false
}
EOF

if ! gh repo view "$REPO" >/dev/null 2>&1; then
  gh repo create "$REPO" --public --description "MAHDI AI ALMAS — premium Android AI coding agents edition" >/dev/null
fi

if ! gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
  gh release create "$TAG" "$APK#mahdi-ai-almas.apk" -R "$REPO" \
    --title "MAHDI AI ALMAS 2.0.0-MAHDI-ALMAS" \
    --notes "MAHDI AI ALMAS 2.0.0-MAHDI-ALMAS — signed universal APK (arm64-v8a + armeabi-v7a), package ai.mahdial. SHA-256: ${SHA}"
else
  gh release upload "$TAG" "$APK#mahdi-ai-almas.apk" -R "$REPO" --clobber
fi

# Push update.json to main of the publishing repo
WORK="$(mktemp -d)"
git clone --depth 1 "https://github.com/${REPO}.git" "$WORK/repo" >/dev/null 2>&1 || true
if [ -d "$WORK/repo/.git" ]; then
  cp "$ROOT/update.json" "$WORK/repo/update.json"
  cp "$ROOT/README-MAHDI-ALMAS.md" "$WORK/repo/README.md"
  cp -f "$ROOT/output/mahdi-icon-playstore-512.png" "$WORK/repo/icon-512.png" 2>/dev/null || true
  git -C "$WORK/repo" add update.json README.md icon-512.png 2>/dev/null || true
  git -C "$WORK/repo" -c user.name="MAHDI AI ALMAS" -c user.email="mahdi@users.noreply.github.com" \
    commit -m "Publish MAHDI AI ALMAS 2.0.0-MAHDI-ALMAS update manifest" >/dev/null 2>&1 || true
  git -C "$WORK/repo" push origin HEAD:main >/dev/null 2>&1 || git -C "$WORK/repo" push origin HEAD:master >/dev/null 2>&1 || true
fi
rm -rf "$WORK"

echo "Published ${APK} to ${REPO} (${SIZE} bytes, sha256 ${SHA})"
echo "Permanent APK URL: ${PERMANENT_APK}"
