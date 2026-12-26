# Building Hostel WiFi from source

## Requirements

- JDK 17 (Android Studio JBR works; source compiles with `--release 8`).
- Android SDK with **platform 34** (or your installed target platform) and **build-tools 36.0.0** or newer.
- Windows: PowerShell 5.1+; any OS: Python 3.8+ (standard library only).

The build scripts detect `JAVA_HOME` and `ANDROID_HOME` / `ANDROID_SDK_ROOT` automatically and pick the platform matching `targetSdkVersion` in `app/AndroidManifest.xml`.

## Windows (PowerShell)

```powershell
.\app\build.ps1 -BuildOnly
```

Optional parameters: `-JavaHome`, `-AndroidSdk`, `-Platform android-34`, `-BuildToolsVersion 36.0.0`, `-KeyStore C:\path\key.jks`, `-KeyAlias myalias`, `-StorePass mypassword`, `-Out C:\path\out.apk`. Omit `-BuildOnly` (or pass `-Install`) to install via `adb` if available.

## Cross-platform (Python)

```sh
python3 build.py                 # build/HostelWiFi-v1.0.0.apk with an ephemeral local key
python3 build.py --release        # releases/HostelWiFi-v1.0.0.apk + refresh releases/SHA256SUMS
python3 build.py --keystore my.jks --alias myalias --storepass mypassword --release
```

`build.py` uses `aapt` when available, otherwise falls back to `aapt2 compile` + `aapt2 link`. It compiles `app/Main.java`, dexes with `d8`, aligns with `zipalign`, signs with `apksigner` and verifies the result.

## Signing keys and updates

If no keystore is supplied, the build generates one under `build/` (ignored by Git). **Android requires the same signing key to install an update over an existing version.** Back up your keystore and passwords privately; never commit a `.jks` file.

The published `releases/HostelWiFi-v1.0.0.apk` is signed with the maintainer's key. A build made with a freshly generated key has a different signature, so uninstall the previously installed version before installing it. Building with the same key reproduces the exact published APK bytes (`521461477435bcc4ae99ef5761bddc0f2deac3cb5351a4c6f84558bcaf7d69cb`).

## Checks

```sh
python3 tests/test_app.py
```

This verifies the repository layout, manifest declarations, key source features, release checksums, and APK badging when `aapt` is on `PATH`. GitHub Actions runs `python3 build.py` and `python3 tests/test_app.py` on every push and pull request and provides the built APK as a downloadable artifact.
