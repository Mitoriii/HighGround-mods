#!/usr/bin/env python3
"""Maintains mods.json, the list of approved mods HighGround's launcher shows.

  python tools/catalogue.py add <mod.zip> [--featured] [--download <https address>]
  python tools/catalogue.py remove <id>
  python tools/catalogue.py check

`add` checks a mod as the launcher does, stores it under mods/<id>/ and writes its entry. `check` verifies
every entry against the files in the repository. Only the standard library is used.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOGUE = ROOT / "mods.json"
CATEGORIES = ["Gameplay", "Characters", "Maps", "Skins", "Weapons", "Music", "Audio", "Interface", "Other"]
# What the launcher refuses to install: programs and scripts.
REFUSED = {".exe", ".dll", ".bat", ".cmd", ".com", ".scr", ".pif", ".cpl", ".msi", ".msp", ".ps1", ".psm1", ".vbs",
           ".vbe", ".js", ".jse", ".wsf", ".wsh", ".hta", ".jar", ".lnk", ".url", ".reg", ".sys", ".drv", ".ocx"}
PREVIEWS = {"preview.png", "preview.jpg", "preview.jpeg"}
HOSTS = ("https://github.com/", "https://raw.githubusercontent.com/")
MAX_IN_REPOSITORY = 25 << 20
ID = re.compile(r"[a-z0-9][a-z0-9_-]{1,47}")


def fail(message):
    sys.exit("error: " + message)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load():
    return json.loads(CATALOGUE.read_text(encoding="utf-8"))


def save(catalogue):
    catalogue["mods"].sort(key=lambda mod: mod["name"].lower())
    CATALOGUE.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def describe(info, problems):
    """Checks the fields a mod.json and a catalogue entry share."""
    for key in ("id", "name", "version", "author", "category", "description"):
        if not isinstance(info.get(key), str) or not info[key].strip():
            problems.append(f'"{key}" is missing')
    if isinstance(info.get("id"), str) and not ID.fullmatch(info["id"]):
        problems.append('"id" must be 2 to 48 lowercase letters, digits, "-" or "_"')
    if info.get("category") not in CATEGORIES:
        problems.append('"category" must be one of ' + ", ".join(CATEGORIES))
    if isinstance(info.get("name"), str) and len(info["name"]) > 80:
        problems.append('"name" is longer than 80 characters')
    if isinstance(info.get("description"), str) and len(info["description"]) > 2000:
        problems.append('"description" is longer than 2000 characters')


def read_zip(path):
    """Returns (mod.json's contents, the picture's name in the zip or None, the problems found)."""
    try:
        archive = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError):
        return None, None, ["it is not a .zip file"]
    problems = []
    with archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        # mod.json at the top, or in the one folder the zip holds.
        prefix = ""
        if "mod.json" not in names:
            tops = {name.split("/")[0] for name in names}
            if len(tops) == 1 and f"{next(iter(tops))}/mod.json" in names:
                prefix = next(iter(tops)) + "/"
            else:
                return None, None, ["no mod.json at the top of the .zip"]
        try:
            info = json.loads(archive.read(prefix + "mod.json").decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as error:
            return None, None, [f"mod.json is not valid JSON ({error})"]
        if not isinstance(info, dict):
            return None, None, ["mod.json is not an object"]
        describe(info, problems)
        picture = None
        files = 0
        for name in names:
            relative = name[len(prefix):]
            if ".." in relative.split("/") or relative.startswith("/") or ":" in relative or "\\" in relative:
                problems.append(f"unsafe path: {name}")
            elif relative.lower() in PREVIEWS:
                picture = name
                if archive.getinfo(name).file_size > 2 << 20:
                    problems.append("the picture is larger than 2 MB")
            elif relative.lower() != "mod.json":
                files += 1
                if pathlib.PurePosixPath(relative).suffix.lower() in REFUSED:
                    problems.append(f"a program or script: {relative}")
            if (archive.getinfo(name).external_attr >> 16) & 0o170000 == 0o120000:
                problems.append(f"a link: {relative}")
        if not files:
            problems.append("no files besides mod.json")
    return info, picture, problems


def add(arguments):
    source = pathlib.Path(arguments.zip)
    if source.suffix.lower() != ".zip" or not source.is_file():
        fail(f"{source} is not a .zip file")
    info, picture, problems = read_zip(source)
    if problems:
        fail(f"{source.name} cannot be approved:\n  - " + "\n  - ".join(problems))
    folder = ROOT / "mods" / info["id"]
    if folder.exists():
        shutil.rmtree(folder)  # an older version's files
    folder.mkdir(parents=True)
    entry = {key: info[key].strip() for key in ("id", "name", "version", "author", "category", "description")}
    if arguments.download:
        if not arguments.download.startswith(HOSTS):
            fail("--download must be an https address on github.com")
        entry["download"] = arguments.download
    else:
        if source.stat().st_size > MAX_IN_REPOSITORY:
            fail("the .zip is over 25 MB: attach it to a release and pass its address with --download")
        stored = folder / f'{info["id"]}-{re.sub(r"[^0-9A-Za-z._-]", "_", info["version"])}.zip'
        shutil.copyfile(source, stored)
        entry["download"] = stored.relative_to(ROOT).as_posix()
    entry["sha256"] = sha256(source)
    entry["size"] = source.stat().st_size
    if picture:
        extension = pathlib.PurePosixPath(picture).suffix.lower()
        with zipfile.ZipFile(source) as archive:
            (folder / f"preview{extension}").write_bytes(archive.read(picture))
        entry["image"] = f'mods/{info["id"]}/preview{extension}'
    else:
        print("note: the mod has no preview.jpg / preview.png; the launcher will show a plain tile")
    # its dates: "added" is the day it was first published and stays; "updated" is the day of its newest version
    catalogue = load()
    today = datetime.date.today().isoformat()
    earlier = next((mod for mod in catalogue["mods"] if mod.get("id") == info["id"]), None)
    entry["added"] = earlier.get("added", today) if earlier else today
    if earlier and (earlier.get("version") != entry["version"] or earlier.get("sha256") != entry["sha256"]):
        entry["updated"] = today
    elif earlier and "updated" in earlier:
        entry["updated"] = earlier["updated"]
    if arguments.featured or (earlier and earlier.get("featured")):  # (a new version stays featured)
        entry["featured"] = True
    catalogue["mods"] = [mod for mod in catalogue["mods"] if mod.get("id") != info["id"]] + [entry]
    save(catalogue)
    print(f'{info["name"]} {info["version"]} is in mods.json ({len(catalogue["mods"])} mods). Commit and push.')


def remove(arguments):
    catalogue = load()
    kept = [mod for mod in catalogue["mods"] if mod.get("id") != arguments.id]
    if len(kept) == len(catalogue["mods"]):
        fail(f'no mod "{arguments.id}" in mods.json')
    catalogue["mods"] = kept
    save(catalogue)
    folder = ROOT / "mods" / arguments.id
    if folder.is_dir() and ID.fullmatch(arguments.id):
        shutil.rmtree(folder)
    print(f"{arguments.id} is withdrawn. Commit and push.")


def check(_arguments):
    try:
        catalogue = load()
    except ValueError as error:
        fail(f"mods.json is not valid JSON ({error})")
    problems = []
    if catalogue.get("format") != 1 or not isinstance(catalogue.get("mods"), list):
        fail('mods.json must be { "format": 1, "mods": [ ... ] }')
    seen = set()
    for mod in catalogue["mods"]:
        name = mod.get("id", "?") if isinstance(mod, dict) else "?"
        found = []
        if not isinstance(mod, dict):
            problems.append("an entry is not an object")
            continue
        describe(mod, found)
        if name in seen:
            found.append("its id is used twice")
        seen.add(name)
        download = mod.get("download", "")
        if not re.fullmatch(r"[0-9a-f]{64}", str(mod.get("sha256", ""))):
            found.append('"sha256" must be 64 lowercase hexadecimal digits')
        if not isinstance(download, str) or not download:
            found.append('"download" is missing')
        elif download.startswith("https://"):
            if not download.startswith(HOSTS):
                found.append('"download" must be on github.com or raw.githubusercontent.com')
        elif ".." in download or ":" in download or not (ROOT / download).is_file():
            found.append(f'"download" names no file in the repository: {download}')
        else:
            stored = ROOT / download
            if sha256(stored) != mod.get("sha256"):
                found.append("the .zip's SHA-256 is not the entry's")
            if stored.stat().st_size != mod.get("size"):
                found.append("the .zip's size is not the entry's")
            info, _picture, inside = read_zip(stored)
            found += inside
            if info and (info.get("id") != mod.get("id") or info.get("version") != mod.get("version")):
                found.append("the .zip's mod.json has another id or version than the entry")
        image = mod.get("image")
        if image is not None and (not isinstance(image, str) or ".." in image or ":" in image
                                  or pathlib.PurePosixPath(image).suffix.lower() not in (".png", ".jpg", ".jpeg")
                                  or not (ROOT / image).is_file()):
            found.append(f'"image" names no .png or .jpg in the repository: {image}')
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(mod.get("added", ""))):
            found.append('"added" must be a date, YYYY-MM-DD')
        if "updated" in mod and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(mod["updated"])):
            found.append('"updated" must be a date, YYYY-MM-DD')
        problems += [f"{name}: {problem}" for problem in found]
    if problems:
        fail("mods.json has problems:\n  - " + "\n  - ".join(problems))
    print(f'mods.json is fine: {len(catalogue["mods"])} mods.')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    adding = commands.add_parser("add", help="approve a mod's .zip")
    adding.add_argument("zip")
    adding.add_argument("--featured", action="store_true", help="list it first in the launcher")
    adding.add_argument("--download", help="where the .zip is published, when it is too large for the repository")
    adding.set_defaults(run=add)
    removing = commands.add_parser("remove", help="withdraw a mod")
    removing.add_argument("id")
    removing.set_defaults(run=remove)
    commands.add_parser("check", help="verify mods.json and the files it names").set_defaults(run=check)
    arguments = parser.parse_args()
    arguments.run(arguments)


if __name__ == "__main__":
    main()
