"""Cross-platform build for the Hostel WiFi Android app. Standard library only.

Usage:
    python build.py                 # build into build/ with a local generated key
    python build.py --release        # write releases/HostelWiFi-v1.0.0.apk and refresh SHA256SUMS
    python build.py --keystore MY.jks --alias myalias --storepass secret --release
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

root = Path(__file__).resolve().parent
app = root / "app"
work = root / "build"
releases = root / "releases"


def exe(name):
    """Resolve an SDK/JDK tool name on Windows and POSIX."""
    if sys.platform == "win32" and not name.endswith((".exe", ".bat")):
        for suffix in (".exe", ".bat"):
            if shutil.which(name + suffix):
                return name + suffix
    if not shutil.which(name):
        raise RuntimeError(f"Build tool not found on PATH: {name}")
    return name


def run(*args, cwd=None):
    print("+", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def find_java(explicit):
    candidates = [explicit, os.environ.get("JAVA_HOME")]
    if sys.platform == "win32":
        candidates += [r"C:\Program Files\Android\Android Studio\jbr"]
    for base in candidates:
        if base and (Path(base) / "bin" / ("javac.exe" if os.name == "nt" else "javac")).is_file():
            return Path(base)
    javac = shutil.which("javac")
    if javac:
        return Path(javac).parent.parent
    raise RuntimeError("JDK not found. Set JAVA_HOME or install a JDK (Android Studio JBR works).")


def find_sdk(explicit):
    candidates = [explicit, os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT")]
    if sys.platform == "win32":
        candidates.append(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk")
    else:
        candidates += [Path.home() / "Android" / "Sdk", Path("/usr/local/lib/android/sdk")]
    for base in candidates:
        if base and (Path(base) / "platforms").is_dir() and (Path(base) / "build-tools").is_dir():
            return Path(base)
    raise RuntimeError("Android SDK not found. Set ANDROID_HOME or ANDROID_SDK_ROOT.")


def version_key(name):
    nums = re.findall(r"\d+", name)
    return tuple(int(n) for n in nums[:3])


def pick_dir(parent, predicate):
    items = sorted((p for p in parent.iterdir() if p.is_dir() and predicate(p.name)),
                   key=lambda p: version_key(p.name))
    if not items:
        raise RuntimeError(f"No suitable folder in {parent}")
    return items[-1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--java-home")
    parser.add_argument("--android-sdk")
    parser.add_argument("--platform")
    parser.add_argument("--build-tools")
    parser.add_argument("--keystore")
    parser.add_argument("--alias", default="hostelwifi")
    parser.add_argument("--storepass", default="localbuild")
    parser.add_argument("--out")
    parser.add_argument("--release", action="store_true", help="Write releases/HostelWiFi-v1.0.0.apk and SHA256SUMS")
    args = parser.parse_args()

    java = find_java(args.java_home)
    sdk = find_sdk(args.android_sdk)
    os.environ["JAVA_HOME"] = str(java)
    os.environ["PATH"] = str(java / "bin") + os.pathsep + os.environ.get("PATH", "")

    manifest = (app / "AndroidManifest.xml").read_text(encoding="utf-8")
    target = re.search(r'targetSdkVersion="(\d+)"', manifest)
    platforms = sdk / "platforms"
    if args.platform:
        plat = args.platform
        if not (platforms / plat / "android.jar").is_file():
            raise RuntimeError(f"Missing {platforms / plat / 'android.jar'}")
    elif target and (platforms / f"android-{target.group(1)}" / "android.jar").is_file():
        plat = f"android-{target.group(1)}"
    else:
        plat = pick_dir(platforms, lambda n: n.startswith("android-") and re.fullmatch(r"android-\d+", n)).name
    android_jar = platforms / plat / "android.jar"

    tools_root = sdk / "build-tools"
    if args.build_tools:
        tools = tools_root / args.build_tools
        if not tools.is_dir():
            raise RuntimeError(f"Missing build-tools {tools}")
    else:
        tools = pick_dir(tools_root, lambda n: re.match(r"^\d+\.\d+", n))
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]

    javac = exe("javac")
    keytool = exe("keytool")
    d8 = exe("d8")
    zipalign = exe("zipalign")
    apksigner = exe("apksigner")
    aapt = shutil.which("aapt") or shutil.which("aapt.exe")
    aapt2 = shutil.which("aapt2") or shutil.which("aapt2.exe")
    if not aapt and not aapt2:
        raise RuntimeError("Neither aapt nor aapt2 found in Android build-tools")
    jar_tool = shutil.which("jar") or shutil.which("jar.exe")

    work.mkdir(exist_ok=True)
    classes = work / "classes"
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir()
    run(javac, "-encoding", "UTF-8", "--release", "8", "-cp", android_jar, "-d", classes, app / "Main.java")

    app_jar = work / "app.jar"
    with ZipFile(app_jar, "w") as z:
        for path in sorted(classes.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(classes).as_posix(), compress_type=ZIP_DEFLATED)

    run(d8, "--min-api", "28", "--lib", android_jar, "--output", work, app_jar)
    dex = work / "classes.dex"
    if not dex.is_file():
        raise RuntimeError("d8 did not produce classes.dex")

    unsigned = work / "unsigned.apk"
    if aapt:
        run(aapt, "package", "-f", "-S", app / "res", "-M", app / "AndroidManifest.xml",
            "-I", android_jar, "-F", unsigned)
        run(aapt, "add", unsigned, "classes.dex", cwd=work)
    else:
        res_zip = work / "res.zip"
        if res_zip.exists():
            res_zip.unlink()
        run(aapt2, "compile", "--dir", app / "res", "-o", res_zip)
        run(aapt2, "link", "-o", unsigned, "-I", android_jar,
            "--manifest", app / "AndroidManifest.xml", res_zip)
        with ZipFile(unsigned, "a") as z:
            z.write(dex, "classes.dex", compress_type=ZIP_STORED)

    aligned = work / "aligned.apk"
    run(zipalign, "-f", "4", unsigned, aligned)

    keystore = Path(args.keystore) if args.keystore else work / "debug-release.jks"
    if not keystore.is_file():
        keystore.parent.mkdir(parents=True, exist_ok=True)
        run(keytool, "-genkeypair", "-alias", args.alias, "-keystore", keystore,
            "-storepass", args.storepass, "-keypass", args.storepass,
            "-keyalg", "RSA", "-validity", "10000", "-dname", "CN=Hostel WiFi")

    if args.out:
        out = Path(args.out).resolve()
    elif args.release:
        releases.mkdir(exist_ok=True)
        out = releases / "HostelWiFi-v1.0.0.apk"
    else:
        out = work / "HostelWiFi-v1.0.0.apk"

    run(apksigner, "sign", "--ks", keystore, "--ks-pass", f"pass:{args.storepass}",
        "--key-pass", f"pass:{args.storepass}", "--out", out, aligned)
    run(apksigner, "verify", out)
    print(f"Built {out}")
    print("SHA-256:", sha256(out.read_bytes()).hexdigest())

    if args.release:
        lines = [f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                 for p in sorted(releases.iterdir()) if p.suffix in (".apk", ".zip")]
        (releases / "SHA256SUMS").write_text("".join(lines), encoding="ascii")
        print("Updated releases/SHA256SUMS")


if __name__ == "__main__":
    main()
