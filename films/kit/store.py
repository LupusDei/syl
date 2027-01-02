"""The private shelf: a draft release on GitHub. This repository is public, and Syl says the names of real children aloud in every film,
so the films, the names, the voice samples, the music and the raw clips lie in a release that was never published.
Only people who may write to the repository can see it. Pressing "Publish" on it would show the children's names to the world, so nothing here ever does."""
from __future__ import annotations

import calendar
import json
import os
import shutil
import subprocess
import tempfile
import time
import zipfile

import tools

REPOSITORY, SHELF = os.environ.get("SYL_FILMS_REPOSITORY", "LupusDei/syl"), "syl-films"
STUDIO = "studio.zip"                                                           # what every new film needs
STUDIO_PARTS = ("names.json", "ids.json", "scripts.md", "voice", "music", "fx")     # and nothing else that lies in films/private


def gh(*arguments: str) -> str:
    return tools.run([tools.program("gh"), *arguments, "-R", REPOSITORY]).stdout


def contents() -> dict:
    """{"isDraft": ..., "assets": [...]} of the shelf. Stops with a plain sentence if this machine may not see it."""
    done = subprocess.run([tools.program("gh"), "release", "view", SHELF, "-R", REPOSITORY, "--json", "isDraft,assets"], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"The private shelf {SHELF} of {REPOSITORY} cannot be seen from here. The user has to sign in with the owner's GitHub account: gh auth login\n{done.stderr.strip()}")
    return json.loads(done.stdout)


def names() -> dict:
    """{file on the shelf: its size}"""
    return {asset["name"]: asset["size"] for asset in contents()["assets"]}


def sums() -> dict:
    """{file on the shelf: its SHA-256}"""
    return {asset["name"]: asset.get("digest", "").replace("sha256:", "") for asset in contents()["assets"]}


def still_private() -> None:
    """Refuse to add anything to a shelf that has been opened to the public."""
    if not contents()["isDraft"]:
        raise SystemExit(f"STOP: the release {SHELF} is public. Nothing was uploaded. Tell the user: everybody can hear the children's names there now.")


def fetch(name: str, folder: str) -> str:
    """One file from the shelf."""
    os.makedirs(folder, exist_ok=True)
    gh("release", "download", SHELF, "-p", name, "-D", folder, "--clobber")
    return os.path.join(folder, name)


def unpack(name: str, folder: str) -> int:
    """Fetch an archive and unpack it into a folder; returns how many files were new. A file that was changed here since stays as it is."""
    with tempfile.TemporaryDirectory() as place:
        with zipfile.ZipFile(fetch(name, place)) as archive:
            return sum(extract(archive, info, folder) for info in harmless(archive, folder))


def harmless(archive: zipfile.ZipFile, folder: str) -> list[zipfile.ZipInfo]:
    """The files of an archive. If one of them wants to be written somewhere else, nothing is unpacked at all."""
    outside = [name for name in archive.namelist() if not inside(folder, name)]
    if outside:
        raise SystemExit(f"The archive wants to write outside {folder}: {outside[:3]}. Nothing was unpacked.")
    return archive.infolist()


def extract(archive: zipfile.ZipFile, info: zipfile.ZipInfo, folder: str) -> bool:
    """Unpack one file, unless the one that is here is as new. It keeps its time, so that every machine knows which one is newer.
    (Times in our archives are UTC, in steps of two seconds.)"""
    path, written = os.path.join(folder, info.filename), calendar.timegm((*info.date_time, 0, 0, 0))
    if os.path.exists(path) and os.path.getmtime(path) >= written:
        return False
    archive.extract(info, folder)
    os.utime(path, (written, written))
    return True


def inside(folder: str, name: str) -> bool:
    """Does a file from an archive stay in the folder it is unpacked into?"""
    root = os.path.realpath(folder)
    return os.path.realpath(os.path.join(root, name)).startswith(root + os.sep)


def upload(*paths: str) -> None:
    """Put files on the shelf; a file of the same name is replaced."""
    still_private()
    gh("release", "upload", SHELF, *paths, "--clobber")


def below(folder: str) -> list[str]:
    """Every file below a folder, as a path inside the folder."""
    return [os.path.relpath(os.path.join(place, f), folder) for place, _, here in os.walk(folder) for f in here]


def files(folder: str, parts: tuple) -> list[str]:
    """Every file in these parts of a folder: files and folders that lie directly in it."""
    return sorted(f for f in below(folder) if f.split(os.sep)[0] in parts and not f.endswith(".DS_Store"))


def pack(folder: str, members: list[str], out: str) -> str:
    """An archive of some files of a folder. Films, music and pictures are packed already, so they are only stored."""
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as archive:
        for name in members:
            path = os.path.join(folder, name)
            info = zipfile.ZipInfo(name.replace(os.sep, "/"), time.gmtime(os.path.getmtime(path))[:6])
            with open(path, "rb") as source, archive.open(info, "w", force_zip64=True) as packed:
                shutil.copyfileobj(source, packed, 1 << 20)
    return out


def refresh(name: str, folder: str) -> int:
    """Bring what another machine has added to an archive since; returns how many files were new. 0 if there is no such archive yet."""
    return unpack(name, folder) if name in names() else 0


def refresh_studio() -> int:
    return refresh(STUDIO, tools.PRIVATE)


def pack_studio(place: str) -> str:
    """The studio as it is now, but never older than the one on the shelf."""
    refresh_studio()
    return pack(tools.PRIVATE, files(tools.PRIVATE, STUDIO_PARTS), os.path.join(place, STUDIO))
