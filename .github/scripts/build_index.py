"""Builds a Mihon extension store (index.json, APKs, icons) from built extensions.

Usage: build_index.py OUT_DIR BASE_URL STORE_NAME BADGE WEBSITE MODULE [MODULE ...]
MODULE is a source folder below src/, such as en/mysource.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ICON = "res/mipmap-xxxhdpi/ic_launcher.png"


def find_apksigner() -> str:
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk:
        found = sorted(
            Path(sdk).glob("build-tools/*/apksigner"),
            key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)],
        )
        if found:
            return str(found[-1])
    tool = shutil.which("apksigner")
    if tool:
        return tool
    sys.exit("apksigner not found: set ANDROID_HOME")


def signing_key(apk: Path) -> str:
    """SHA-256 of the APK's certificate, the form Mihon compares against."""
    out = subprocess.run(
        [find_apksigner(), "verify", "--print-certs", str(apk)],
        check=True, capture_output=True, text=True,
    ).stdout
    if "CN=Android Debug" in out:
        sys.exit(f"{apk.name} is signed with the debug key: signingkey.jks was missing")
    keys = set(re.findall(r"certificate SHA-256 digest: ([0-9a-f]{64})", out))
    if len(keys) != 1:
        sys.exit(f"{apk.name}: expected one signing certificate, found {len(keys)}")
    return keys.pop()


def find_icon(module: str, theme: str | None) -> Path:
    candidates = [Path("src", module, ICON)]
    if theme:
        candidates.append(Path("lib-multisrc", theme, ICON))
    candidates.append(Path("core/src/main", ICON))
    for path in candidates:
        if path.exists():
            return path
    sys.exit(f"{module}: no icon found")


def main() -> None:
    if len(sys.argv) < 7:
        sys.exit(__doc__)
    out, base_url, store_name, badge, website, *modules = sys.argv[1:]
    out_dir = Path(out)
    for folder in ("apk", "icon"):
        (out_dir / folder).mkdir(parents=True, exist_ok=True)

    extensions, keys = [], set()
    for module in modules:
        build = Path("src", module, "build")
        info = json.loads((build / "keiyoushi-source-info.json").read_text("utf-8"))
        apks = list((build / "outputs/apk/release").glob("*.apk"))
        if len(apks) != 1:
            sys.exit(f"{module}: expected one release APK, found {len(apks)}")
        apk, package = apks[0], info["packageName"]
        keys.add(signing_key(apk))
        shutil.copy(apk, out_dir / "apk" / apk.name)
        shutil.copy(find_icon(module, info.get("theme")), out_dir / "icon" / f"{package}.png")

        extensions.append({
            "name": info["name"],
            "packageName": package,
            "resources": {
                "apkUrl": f"{base_url}/apk/{apk.name}",
                "iconUrl": f"{base_url}/icon/{package}.png",
            },
            "extensionLib": info["extensionLib"],
            "versionCode": info["versionCode"],
            "versionName": info["versionName"],
            "contentWarning": ["UNSPECIFIED", "SAFE", "MIXED", "NSFW"][info["contentWarning"]],
            "sources": [
                {
                    "id": source["id"],
                    "name": source["name"],
                    "language": source["lang"],
                    "homeUrl": source["baseUrl"],
                    "mirrorUrls": source.get("mirrorUrls", []),
                }
                for source in info["sources"]
            ],
        })

    if len(keys) != 1:
        sys.exit("The APKs are signed with different keys")

    index = {
        "name": store_name,
        "badgeLabel": badge,
        "signingKey": keys.pop(),
        "contact": {"website": website},
        "extensionList": {"extensions": extensions},
    }
    (out_dir / "index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", "utf-8"
    )
    print(f"Wrote {len(extensions)} extension(s) to {out_dir / 'index.json'}")


if __name__ == "__main__":
    main()
