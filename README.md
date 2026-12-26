# Hostel WiFi for MIET

[![Build APK](https://github.com/BeyondRachit/MIET-Hostel-WiFi/actions/workflows/build.yml/badge.svg)](https://github.com/BeyondRachit/MIET-Hostel-WiFi/actions/workflows/build.yml)

A root-free Android app for **MIET hostel Wi-Fi**. Sign in with your own roll number and password, optionally save that login encrypted with Android Keystore, and let the app sign in again after a restart or when Wi-Fi returns.

[**Download v1.1.0 APK**](releases/HostelWiFi-v1.1.0.apk) · [SHA-256](releases/SHA256SUMS) · [Full source](app/) · [Build guide](docs/BUILD.md) · [MIT license](LICENSE)

| Home | History |
| --- | --- |
| ![Home screen](docs/screenshots/Login-options.png) | ![Login history](docs/screenshots/Recovery-check.png) |

Install the signed APK on a personal Android phone or tablet (Android 9 / API 28 or newer). Join a trusted MIET Wi-Fi network and enter your own roll number and password. **Save for auto sign-in is off by default.** If selected, the login is saved only after a successful MIET sign-in. No credentials, roll numbers or signing keys are included in this repository.

## Features

- Manual sign-in and sign-out, with optional encrypted password saving (Android Keystore, per Android user profile).
- **Auto sign-in** after Android unlocks following a restart.
- **When Wi-Fi returns**: checks the internet before submitting a login; skips sign-in if already online or if the portal changed.
- **Sign out before shutdown**: uses the normal Android power menu to free the active login slot while Wi-Fi is still available.
- **Pause auto sign-in for laptop use** on sign-out, **Resume saved login**, and **Enter a different password**.
- **Switch account** (signs out and forgets the previous login on confirmation), **Switch Wi-Fi** (signs out first, then opens Android settings), **Check connection**, and one delayed retry when MIET reports a login limit.
- Local **History** tab with the latest 96 connection events and a clear button.
- Ongoing notification for Wi-Fi/shutdown monitoring and a **Switch Wi-Fi** shortcut.
- No root, Magisk, privileged commands or custom ROM required.
- Battery-friendly background: no always-on service by default, adaptive glass UI in light and dark mode, ripple feedback, cached icons, and faster network probes.

## Works on which phones and networks?

The app runs on **any Android 9+ (API 28+) phone or tablet** — phones, tablets, different screen sizes and light/dark themes. The sign-in flow itself is written for the **MIET hostel gateway** (`192.168.176.1:8090`, hostel subnet `192.168.176.0–192.168.191.255`, MIET's XML portal and roll-number format). It will not sign in to a different college or generic captive portal without adapting those gateway constants in `app/Main.java`.

## Battery and background behaviour

- **No permanent background service by default.** The optional "Sign out before shutdown" monitor is off on fresh installs; turning it on keeps a silent notification active so the Android power menu can release your session.
- While **Auto sign-in** and **When Wi-Fi returns** are on, Android runs one lightweight JobScheduler check about every **15 minutes** (batched by the OS with other apps) and an immediate check when you open the app.
- While the app is open, a temporary Android network callback reacts instantly to Wi-Fi drop and return; it is unregistered when you leave the app.
- Turning off Auto sign-in or When Wi-Fi returns cancels scheduled jobs. No wake locks, no polling loop, no constant CPU or GPS use.

## Using your account on a laptop

1. Tap **Sign out** and leave **Pause auto sign-in for laptop use** checked.
2. Wait for the signed-out state, then log in on the laptop using the MIET portal.
3. Sign out on the laptop before tapping **Resume saved login** on the tablet.

To sign out just for now and let the next restart or reconnect sign in, uncheck Pause. This retains the saved login. Turning off **Auto sign-in** in Settings removes the encrypted password but does not end an existing session.

### Another person on the tablet

**Switch account** signs out the current known session and erases the previous saved login on confirmation. If already offline, forgetting the login does not close a server session on a different IP. A different user should enter their own login. On shared devices, leave password saving off.

### Switching rooms

While still online on the old network, choose **Switch Wi-Fi** on Home or expand the Hostel WiFi notification and tap **Switch Wi-Fi**. Confirm **Sign out & choose**, then select the destination in Android settings. Switching directly from the system list can leave the old session active. A new IP may be assigned even if you return to the same room. The countdown shown on Home is the time until an app retry is due, not the remaining lifetime of a gateway session; Android may defer the job.

### Reconnecting and power cuts

Android chooses among saved networks with Auto-join enabled. Forget a network in Android settings to remove it from automatic selection. After a sudden outage another IP may still hold the session: a login limit response can schedule one automatic retry after about five minutes. This is not the gateway expiry time; ask hostel IT to confirm expiry or disconnect a stale session. A power outage alone does not establish that an IP address changed, and the app cannot turn on a powered-off router or force an Android Wi-Fi association.

Keep the Hostel WiFi notification active for reconnect and shutdown detection; force-stopping the app can prevent it. If the scheduled retry still hits the login limit, use **Retry saved login** on Home once the old session is released. When auto sign-in is paused, **Resume saved login** and **Enter a different password** are available. The new password is saved only after a successful sign-in.

## Reading History

History records the latest 96 local events with timestamps and elapsed Android uptime:

- **Wi-Fi disconnected** — the link dropped.
- **Internet lost** — Wi-Fi remained connected, but internet validation disappeared.
- **MIET accepted** — the portal accepted the login response.
- **Internet verified • HTTP 204** — the tablet reached a public website.

These events are observations, not proof of a power-cut cause. Transient portal connection errors before password submission can trigger two extra checks after roughly 15 and 45 seconds; a login limit allows only one delayed retry. Android controls timing.

If MIET signed you in but websites still fail, tap **Check connection** and check **Private DNS** in Android settings. A direct connection can work while website names fail to resolve.

## Privacy and security

MIET uses unencrypted HTTP. Subnet and page fingerprint checks cannot authenticate a network, so use this app only on trusted hostel Wi-Fi. Saved passwords are encrypted on the tablet with Android Keystore and bound to the Android user profile; turning off Auto sign-in deletes the key and encrypted password. Internet probes contact Google (`generate_204`) and Cloudflare (`1.1.1.1`). `android:allowBackup="false"` keeps app data out of backups. History is stored locally and can be cleared at any time.

## Compatibility

- Package `local.miet.wifi` · version `1.1.0` (version code `2`). Previous signed `1.0.0` APK is kept in `releases/` for reference.
- Android 9+ (API 28 minimum, API 34 target); phones and tablets. Verified on Android 16 tablets.
- The login path targets the MIET hostel gateway `http://192.168.176.1:8090/` and hostel subnet `192.168.176.0–192.168.191.255`.
- Android background restrictions can affect recovery. Windows and iOS do not run this APK natively.

## Project structure

```
MIET-Hostel-WiFi/
├── README.md                   this guide
├── LICENSE                     MIT
├── build.py                    cross-platform Python build + checksum refresh
├── app/
│   ├── Main.java               activity, foreground monitor, boot receiver, reconnect job
│   ├── AndroidManifest.xml
│   ├── build.ps1               Windows PowerShell build & sign
│   └── res/drawable/icon.xml   launcher icon
├── docs/
│   ├── BUILD.md                build, signing and update instructions
│   └── screenshots/
├── releases/
│   ├── HostelWiFi-v1.1.0.apk   signed release APK (v1.0.0 kept for reference)
│   └── SHA256SUMS
├── tests/test_app.py           structural and integrity checks
└── .github/workflows/build.yml CI build from source
```

## Build and verify

```powershell
# Windows (PowerShell)
.\app\build.ps1 -BuildOnly
```

```sh
# Linux / macOS / Windows (Python 3, standard library)
python3 build.py
python3 tests/test_app.py
```

See [docs/BUILD.md](docs/BUILD.md) for JDK/SDK requirements, signing keys and update compatibility. GitHub Actions builds a fresh APK from source on every push and pull request.

[Report an issue](https://github.com/BeyondRachit/MIET-Hostel-WiFi/issues) with your Android version, app version and a description of the connection state. Omit roll numbers, passwords and personal logs.
