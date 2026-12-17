"""Tests of the packaging: the versions agree, and the files that make the
RPM and the AppImage are sound."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

import pytest

from py_tuner import __version__

ROOT = Path(__file__).resolve().parent.parent


def spec_field(name: str) -> str:
    m = re.search(rf"^{name}:\s*(\S+)", (ROOT / "packaging/py-tuner.spec").read_text(), re.M)
    return m.group(1) if m else ""


def test_versions_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["version"] == __version__
    assert spec_field("Version") == __version__, "bump the spec: rpmdev-bumpspec -n VERSION"
    metainfo = (ROOT / "packaging/io.github.nivaca.py-tuner.metainfo.xml").read_text()
    assert re.search(r'<release version="([^"]+)"', metainfo)[1] == __version__, "add the release to the metainfo"


def test_licence():
    """GPL-3.0-or-later everywhere."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["license"] == "GPL-3.0-or-later" and spec_field("License") == "GPL-3.0-or-later"
    assert "<project_license>GPL-3.0-or-later</project_license>" in (
        ROOT / "packaging/io.github.nivaca.py-tuner.metainfo.xml").read_text()


def test_spec_changelog_has_this_version():
    changelog = (ROOT / "packaging/py-tuner.spec").read_text().split("%changelog", 1)[1]
    first = next(line for line in changelog.splitlines() if line.startswith("*"))
    assert first.rstrip().endswith(f"- {__version__}-{spec_field('Release').split('%')[0]}")


@pytest.mark.skipif(not shutil.which("desktop-file-validate"), reason="desktop-file-utils not installed")
def test_desktop_file():
    r = subprocess.run(["desktop-file-validate", str(ROOT / "packaging/py-tuner.desktop")],
                       capture_output=True, text=True)
    assert r.stdout + r.stderr == ""



def test_scripts_parse():
    assert subprocess.run(["bash", "-n", str(ROOT / "packaging/build-rpm.sh")]).returncode == 0
    for tool in ("release.py", "bundle-appimage.py", "build-libs.py", "icons.py", "manual_images.py", "terminal_images.py", "manpage.py",
                 "sign_release.py", "zenodo.py"):
        compile((ROOT / "tools" / tool).read_text(), tool, "exec")


@pytest.mark.skipif(not shutil.which("rpmspec"), reason="rpm-build not installed")
def test_spec_parses():
    r = subprocess.run(["rpmspec", "-q", "--srpm", "--qf", "%{version}", str(ROOT / "packaging/py-tuner.spec")],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == __version__, r.stderr


def pinned_key() -> str:
    m = re.search(r'SIGNING_KEY="\$\{SIGNING_KEY:-([0-9A-F]{40})\}"', (ROOT / "packaging/build-rpm.sh").read_text())
    assert m, "build-rpm.sh must pin the project's signing key"
    return m.group(1)


@pytest.mark.skipif(not shutil.which("gpg"), reason="gpg not installed")
def test_the_shipped_key_is_the_pinned_one(tmp_path):
    r = subprocess.run(["gpg", "--batch", "--with-colons", "--show-keys",
                        str(ROOT / "packaging/RPM-GPG-KEY-py-tuner")],
                       capture_output=True, text=True, env={"GNUPGHOME": str(tmp_path), "PATH": "/usr/bin:/bin"})
    fprs = [line.split(":")[9] for line in r.stdout.splitlines() if line.startswith("fpr:")]
    assert fprs and fprs[0] == pinned_key()


@pytest.mark.skipif(not all(shutil.which(t) for t in ("gpg", "git", "rpmbuild", "rpmspec")),
                    reason="gpg, git or rpm-build not installed")
def test_signing_without_the_key_says_how_to_import_it(tmp_path):
    """--sign uses only the pinned key: with an empty keyring it stops before building."""
    env = {"GNUPGHOME": str(tmp_path), "PATH": "/usr/bin:/bin", "RPMSIGN": "/bin/true"}
    r = subprocess.run(["bash", str(ROOT / "packaging/build-rpm.sh"), "--sign"], capture_output=True, text=True,
                       env=env)
    assert r.returncode == 1
    assert f"no secret key matching {pinned_key()}" in r.stderr and "gpg --import" in r.stderr



def test_the_libraries_are_pinned():
    """tools/build-libs.py builds PortAudio from its source, checked by its SHA-256, for glibc 2.28."""
    text = (ROOT / "tools/build-libs.py").read_text()
    assert len(re.findall(r'"sha256": "[0-9a-f]{64}"', text)) == 1
    assert 'TARGET = "x86_64-linux-gnu.2.28"' in text and re.search(r'"ziglang==[0-9.]+"', text)


def test_the_manual_is_up_to_date():
    """The manual pages are the help of the command line (tools/manpage.py)."""
    import sys

    r = subprocess.run([sys.executable, str(ROOT / "tools/manpage.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.mark.skipif(not shutil.which("appstreamcli"), reason="appstream not installed")
def test_metainfo():
    r = subprocess.run(["appstreamcli", "validate", "--no-net", "--pedantic",
                        str(ROOT / "packaging/io.github.nivaca.py-tuner.metainfo.xml")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_icons():
    """The icons of every size, made from the SVG by tools/icons.py, for the menus, macOS and Windows."""
    icons = ROOT / "src/py_tuner/icons"
    for n in (16, 22, 24, 32, 48, 64, 96, 128, 192, 256, 512):
        assert (icons / f"linux/hicolor/{n}x{n}/apps/py-tuner.png").is_file()
    assert (icons / "linux/hicolor/scalable/apps/py-tuner.svg").read_bytes() == (icons / "py-tuner.svg").read_bytes()
    assert (icons / "macos/py-tuner.icns").read_bytes()[:4] == b"icns"
    assert (icons / "windows/py-tuner.ico").is_file()


@pytest.mark.skipif(shutil.which("bash") is None or __import__("os").name == "nt", reason="AppRun is bash, for Linux")
def test_the_appimage_starts_the_program(tmp_path):
    """The AppImage's AppRun runs the program with its own Python, passing on what it was given."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("bundle", ROOT / "tools" / "bundle-appimage.py")
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    fake = tmp_path / "python"
    fake.write_text('#!/bin/bash\necho "$@"\n')  # (says what it was asked to run)
    fake.chmod(0o755)
    apprun = tmp_path / "AppRun"
    apprun.write_text(bundle.APPRUN % {"python": "python", "x11": "opt/x11-libs"})
    apprun.chmod(0o755)
    out = subprocess.run([str(apprun), "tui", "-a", "442"], capture_output=True, text=True, check=True,
                         env={"PATH": "/usr/bin:/bin", "PYTHONPATH": "/elsewhere"}).stdout.strip()
    assert out == "-m py_tuner tui -a 442"


def test_the_bundled_portaudio_is_used(tmp_path, monkeypatch):
    """With a libportaudio.so.2 in the package (the AppImage's), sounddevice is pointed at it."""
    import ctypes.util
    import sys

    from py_tuner import audio

    calls = []
    fake = tmp_path / "libportaudio.so.2"
    fake.write_bytes(b"")
    monkeypatch.setattr(audio, "BUNDLED_PORTAUDIO", fake)
    monkeypatch.delitem(sys.modules, "sounddevice", raising=False)

    class Module:
        pass

    def fake_import(name, *args, **kwargs):
        if name == "sounddevice":
            calls.append(ctypes.util.find_library("portaudio"))
            return Module()
        return real_import(name, *args, **kwargs)

    import builtins

    real_import = builtins.__import__
    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert isinstance(audio.sounddevice(), Module)
    assert calls == [str(fake)]
    assert ctypes.util.find_library("portaudio") != str(fake)  # (put back afterwards)


def test_keep_in_dist(tmp_path):
    """dist/ keeps the newest source package and ZIP, in place of older ones; anything else there stays."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("release", ROOT / "tools" / "release.py")
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    out = tmp_path / "build" / "release"
    out.mkdir(parents=True)
    for made, _ in release.KEPT:
        (tmp_path / made).write_text("new")
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "py_tuner-0.0.1.tar.gz").write_text("old")
    (dist / "py-tuner-0.0.1.zip").write_text("old")
    (dist / "py-tuner-0.0.1-1.fc45.noarch.rpm").write_text("rpm")
    assert release.keep_in_dist(tmp_path) == 0
    names = sorted(p.name for p in dist.iterdir())
    assert names == sorted(["py-tuner-0.0.1-1.fc45.noarch.rpm", Path(release.SDIST).name, Path(release.ZIP).name])


def _bundle():
    import importlib.util

    spec = importlib.util.spec_from_file_location("bundle_x11", ROOT / "tools" / "bundle-appimage.py")
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    return bundle


def _fake_deb(files: dict, links: dict) -> bytes:
    """A Debian package with FILES {path: bytes} and LINKS {path: target} in its data.tar.xz."""
    import io
    import tarfile

    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:xz") as t:
        for path, contents in files.items():
            info = tarfile.TarInfo("./" + path)
            info.size = len(contents)
            t.addfile(info, io.BytesIO(contents))
        for path, target in links.items():
            info = tarfile.TarInfo("./" + path)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            t.addfile(info)
    out = b"!<arch>\n"
    for member, body in (("debian-binary", b"2.0\n"), ("data.tar.xz", data.getvalue())):
        out += f"{member:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(body):<10}`\n".encode() + body
        if len(body) % 2:
            out += b"\n"
    return out


def test_the_x11_libraries_under_their_soname(tmp_path, monkeypatch):
    """Each library of the Debian packages goes in under its soname, with the package's copyright notice."""
    import hashlib

    bundle = _bundle()
    lib = "usr/lib/x86_64-linux-gnu/"
    deb = _fake_deb({lib + "libxcb-cursor.so.0.0.0": b"ELF cursor",
                     "usr/share/doc/libxcb-cursor0/copyright": b"MIT notice",
                     "usr/share/doc/libxcb-cursor0/README": b"text"},
                    {lib + "libxcb-cursor.so.0": "libxcb-cursor.so.0.0.0"})
    path = tmp_path / "libxcb-cursor0_0.1_amd64.deb"
    path.write_bytes(deb)
    monkeypatch.setattr(bundle, "download", lambda url, to: path)  # (nada se descarga)
    monkeypatch.setattr(bundle, "X11_DEBS", (("pool/x/libxcb-cursor0_0.1_amd64.deb",
                                              hashlib.sha256(deb).hexdigest()),))
    out = tmp_path / "libs"
    bundle.x11_libs(out)
    assert sorted(p.name for p in out.iterdir()) == ["copyright", "libxcb-cursor.so.0"]
    assert (out / "libxcb-cursor.so.0").read_bytes() == b"ELF cursor"
    assert (out / "copyright" / "libxcb-cursor0").read_bytes() == b"MIT notice"
    # A wrong sum stops the build, and the package is deleted, to be downloaded again
    monkeypatch.setattr(bundle, "X11_DEBS", (("pool/x/libxcb-cursor0_0.1_amd64.deb", "0" * 64),))
    with pytest.raises(OSError):
        bundle.x11_libs(tmp_path / "other")
    assert not path.exists()
    with pytest.raises(OSError):
        bundle.deb_files(b"not an archive")


def test_the_x11_packages_are_pinned():
    bundle = _bundle()
    for path, sha256 in bundle.X11_DEBS:
        assert path.startswith("pool/main/"), path
        assert re.fullmatch(r"[0-9a-f]{64}", sha256)
    assert bundle.X11_HOOK.is_file()
    assert "PY_TUNER_X11_LIBS" in bundle.APPRUN


def test_the_x11_hook_does_nothing_without_its_folder(monkeypatch):
    """Outside the AppImage (no folder), the hook loads nothing."""
    import importlib.util

    monkeypatch.delenv("PY_TUNER_X11_LIBS", raising=False)
    spec = importlib.util.spec_from_file_location("x11_hook", ROOT / "packaging" / "appimage" / "x11_libs.py")
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    assert hook._py_tuner_x11_libs() == []
    assert hook._py_tuner_x11_libs("/no/such/folder") == []
