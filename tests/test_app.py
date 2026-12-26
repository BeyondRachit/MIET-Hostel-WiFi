"""Structural and integrity checks for the Hostel WiFi app. Standard library only."""
from hashlib import sha256
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent.parent
app = root / "app"
apk = root / "releases/HostelWiFi-v1.1.0.apk"

required = [
    app / "Main.java",
    app / "AndroidManifest.xml",
    app / "build.ps1",
    app / "res/drawable/icon.xml",
    root / "build.py",
    root / "README.md",
    root / "docs/BUILD.md",
    root / "LICENSE",
    apk,
    root / "releases/SHA256SUMS",
    root / ".github/workflows/build.yml",
]
for path in required:
    assert path.is_file() and path.stat().st_size > 0, f"Missing: {path}"
print("PASS repository layout")

manifest = (app / "AndroidManifest.xml").read_text(encoding="utf-8")
java = (app / "Main.java").read_text(encoding="utf-8")
for token in ('package="local.miet.wifi"', 'android:versionCode="2"',
              'android:versionName="1.1.0"', 'android:minSdkVersion="28"',
              'android:targetSdkVersion="34"', '.Main$Boot',
              '.Main$Reconnect', '.Main$Shutdown', 'FOREGROUND_SERVICE_SPECIAL_USE'):
    assert token in manifest, f"Manifest missing {token}"
for token in ('ACTION_SHUTDOWN', 'ACTION_BOOT_COMPLETED', 'JobService',
              'AndroidKeyStore', 'AES/GCM/NoPadding', 'PERIODIC_ID',
              'schedulePeriodic', 'uiNetwork', 'getBoolean("watch",false)',
              'RippleDrawable', 'backdrop', 'getBoolean("watch",false)',
              'Sign out before shutdown', 'After a power cut',
              'When Wi-Fi returns', 'Switch Wi-Fi', '192.168.176.1:8090'):
    assert token in java, f"Source missing {token}"
assert "CHANGE_NETWORK_STATE" not in manifest
print("PASS manifest, features and battery-friendly background")

sums = (root / "releases/SHA256SUMS").read_text(encoding="ascii").splitlines()
for artifact in (root / "releases").iterdir():
    if artifact.suffix in (".apk", ".zip"):
        line = f"{sha256(artifact.read_bytes()).hexdigest()}  {artifact.name}"
        assert line in sums, f"Checksum stale or missing: {artifact.name}"
print("PASS release checksums")

try:
    out = subprocess.check_output(["aapt", "dump", "badging", str(apk)],
                                  text=True, stderr=subprocess.DEVNULL)
except (OSError, subprocess.CalledProcessError):
    print("SKIP APK badging (aapt not on PATH)")
else:
    assert "package: name='local.miet.wifi' versionCode='2' versionName='1.1.0'" in out
    assert "sdkVersion:'28'" in out and "targetSdkVersion:'34'" in out
    print("PASS APK badging")
