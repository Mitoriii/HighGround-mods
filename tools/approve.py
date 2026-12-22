#!/usr/bin/env python3
"""Approves the mod proposed in a "Submit a mod" issue: run by .github/workflows/approve.yml when the
maintainer puts the `approved` label on the issue.

It reads the issue's text from the ISSUE_BODY environment variable, downloads the one .zip named under
"The mod" (a file attached to the issue, or a release file, on github.com), and adds it with catalogue.py.
What happened is written to the file named by the RESULT environment variable, for the issue's comment.
Only the standard library is used.
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

TOOLS = pathlib.Path(__file__).resolve().parent
MAX_DOWNLOAD = 200 << 20
MAX_IN_REPOSITORY = 25 << 20
LINK = re.compile(r"https://github\.com/[A-Za-z0-9._~%/+-]+\.zip\b", re.IGNORECASE)
RELEASE = re.compile(r"https://github\.com/[^/]+/[^/]+/releases/download/[^/]+/[^/]+", re.IGNORECASE)


class Refused(Exception):
    pass


def section(body, title):
    """The text under an issue form's `### title` heading."""
    found = re.search(r"^###\s+" + re.escape(title) + r"\s*$(.*?)(?=^###\s|\Z)", body, re.MULTILINE | re.DOTALL)
    return found.group(1) if found else ""


def find_link(body):
    links = sorted(set(LINK.findall(section(body, "The mod"))))
    if not links:
        raise Refused('No .zip on github.com was found under "The mod": attach the .zip to the issue, or link a '
                      "release file of a GitHub repository.")
    if len(links) > 1:
        raise Refused('Several .zip files are named under "The mod"; there must be exactly one:\n'
                      + "\n".join(f"- {link}" for link in links))
    return links[0]


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new):
        if urllib.parse.urlsplit(new).scheme != "https":
            raise Refused("The download was redirected away from https.")
        return super().redirect_request(request, file, code, message, headers, new)


def download(link, target):
    opener = urllib.request.build_opener(HttpsOnly)
    try:
        with opener.open(urllib.request.Request(link, headers={"User-Agent": "HighGround-mods"}), timeout=60) as reply, \
                open(target, "wb") as file:
            size = 0
            for block in iter(lambda: reply.read(1 << 20), b""):
                size += len(block)
                if size > MAX_DOWNLOAD:
                    raise Refused("The .zip is larger than 200 MB.")
                file.write(block)
    except OSError as error:
        raise Refused(f"The .zip could not be downloaded from {link} ({error}).") from error
    return size


def approve(body, folder):
    link = find_link(body)
    target = pathlib.Path(folder) / re.sub(r"[^0-9A-Za-z._-]", "_", link.rsplit("/", 1)[1])
    size = download(link, target)
    command = [sys.executable, str(TOOLS / "catalogue.py"), "add", str(target)]
    if size > MAX_IN_REPOSITORY:
        if not RELEASE.fullmatch(link):
            raise Refused("The .zip is over 25 MB, so it must be a release file of a GitHub repository.")
        command += ["--download", link]
    added = run(command).strip().splitlines()[-1]
    run([sys.executable, str(TOOLS / "catalogue.py"), "check"])
    return added.removesuffix(" Commit and push.")


def run(command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise Refused((done.stderr or done.stdout).strip().removeprefix("error: "))
    return done.stdout


def main():
    result = pathlib.Path(os.environ.get("RESULT", "result.md"))
    try:
        with tempfile.TemporaryDirectory() as folder:
            added = approve(os.environ.get("ISSUE_BODY", ""), folder)
    except Refused as refused:
        result.write_text("This mod could not be added to the catalogue:\n\n" + str(refused) + "\n", encoding="utf-8")
        sys.exit(1)
    result.write_text("Approved: " + added + " It appears in the launcher's **Mods** page at its next refresh.\n",
                      encoding="utf-8")
    print(added)


if __name__ == "__main__":
    main()
