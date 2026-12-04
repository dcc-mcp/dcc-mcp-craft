"""Opt-in Linux CI: fetch one audited official CLI through the existing gh CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

PROFILES = {
    "deckcraft": {
        "tag": "v0.11.1",
        "commit": "9ec39267931c0163dd5648c879043edcb9603cb8",
        "archive": "deckcraft-0.11.1-linux-x86_64.tar.gz",
        "archive_bytes": 81604109,
        "archive_sha256": "7bf57a10a4fcf7673ecb669b64e0e545475780ef3e4ee6bf603aeb00f544e69c",
        "sums_sha256": "3ac9bfe620986f1c37234367b74c0f518aeb0e3b77c7b1ff8a97737275fb5337",
        "license_mit_sha256": "90e96fef569474cd526350e716e4b05dd32f179ca96d39d61e6b928485e35406",
        "notice_sha256": "e1a258c4eaf704ef7bc0592784ca3b406144d35fd0f5a045c84ae55e0f1bb6e0",
    },
    "effectcraft": {
        "tag": "v0.16.0",
        "commit": "9581b53c3f8945683252af0eb5fac79e0e43aed4",
        "archive": "effectcraft-0.16.0-linux-x86_64.tar.gz",
        "archive_bytes": 64233249,
        "archive_sha256": "91b40da9e18be49157467a96db7b2fbf7c20b5182d8c415c59bed51591bc1de0",
        "sums_sha256": "24e98baf33d5defab5dd932acb69545224b6decf84519517addde038869e9f3f",
        "license_mit_sha256": "7b6db9a363688683feacdf9b528f059637f2e5d2edbacd8720fc9b26781c9abe",
        "notice_sha256": "b58d5fdf0f7f90236118eb81903f765a4644eea9d3ac7eeaa552732d1b337111",
    },
}
MAX_CLI = 256 * 1024 * 1024


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def extract_cli(archive, output, product):
    """Publish only one bounded regular CLI, never a complete GUI archive."""
    basename = product + "-cli"
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        if not 0 < len(members) <= 4096:
            raise ValueError("unexpected archive member count")
        seen, matches = set(), []
        for member in members:
            path = PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts or "\\" in member.name or member.name in seen:
                raise ValueError("unsafe or duplicate archive member")
            seen.add(member.name)
            if path.name == basename:
                matches.append(member)
        if len(matches) != 1 or not matches[0].isfile() or not 0 < matches[0].size <= MAX_CLI:
            raise ValueError("one bounded regular CLI member is required")
        member = matches[0]
        stream = bundle.extractfile(member)
        if stream is None:
            raise ValueError("CLI member cannot be read")
        target = output / basename
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        with stream, os.fdopen(os.open(target, flags, 0o700), "wb") as destination:
            shutil.copyfileobj(stream, destination, length=1024 * 1024)
        if target.stat().st_size != member.size:
            raise ValueError("CLI member length differs")
        return target, member.name


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", choices=sorted(PROFILES), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if sys.platform != "linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        parser.error("this pinned qualification artifact is only for Linux x86_64")
    profile, product = PROFILES[args.product], args.product
    repository = "storytold/" + product
    actual_commit = subprocess.check_output(
        ["gh", "api", "repos/" + repository + "/commits/" + profile["tag"], "--jq", ".sha"],
        text=True,
        timeout=30,
    ).strip()
    if actual_commit != profile["commit"]:
        raise ValueError("release tag no longer resolves to the audited source/license commit")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    with tempfile.TemporaryDirectory(prefix="official-download-", dir=output) as download:
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                profile["tag"],
                "--repo",
                repository,
                "--pattern",
                profile["archive"],
                "--pattern",
                "SHA256SUMS.txt",
                "--dir",
                download,
            ],
            check=True,
            timeout=120,
        )
        archive, sums = Path(download) / profile["archive"], Path(download) / "SHA256SUMS.txt"
        if archive.stat().st_size != profile["archive_bytes"] or sums.stat().st_size > 65536:
            raise ValueError("official artifact length differs or checksum file exceeds bounds")
        if digest(archive) != profile["archive_sha256"] or digest(sums) != profile["sums_sha256"]:
            raise ValueError("official release checksum mismatch; nothing will execute")
        lines = [line.split(maxsplit=1) for line in sums.read_text(encoding="utf-8").splitlines() if line.strip()]
        hashes = [parts[0] for parts in lines if len(parts) == 2 and parts[1].lstrip(" *") == profile["archive"]]
        if hashes != [profile["archive_sha256"]]:
            raise ValueError("official checksum entry is missing or ambiguous")
        cli, member = extract_cli(archive, output, product)
        receipt = {
            "repository": repository,
            "tag": profile["tag"],
            "source_commit": profile["commit"],
            "archive": profile["archive"],
            "archive_bytes": profile["archive_bytes"],
            "archive_sha256": profile["archive_sha256"],
            "checksum_file_sha256": profile["sums_sha256"],
            "cli_member": member,
            "cli_bytes": cli.stat().st_size,
            "cli_sha256": digest(cli),
            "root_code_license": "MIT OR Apache-2.0; NOTICE and third-party terms remain separate",
            "license_mit_sha256": profile["license_mit_sha256"],
            "license_apache_sha256": "0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594",
            "notice_sha256": profile["notice_sha256"],
            "gui_or_installer_launched": False,
        }
        (output / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(receipt))


if __name__ == "__main__":
    main()
