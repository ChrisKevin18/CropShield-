from dataclasses import dataclass
import hashlib
import shutil
import stat
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from config.config import EXPECTED_ARCHIVES, EXTRACTED, RAW
from config.io import read_json, write_json

MAX_EXTRACTED_BYTES = 30 * 1024**3
MAX_MEMBERS = 200_000
MAX_NESTED_DEPTH = 3
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    f"{prefix}{digit}" for prefix in ("COM", "LPT") for digit in "123456789¹²³"
}
WINDOWS_INVALID = set('<>:"|?*')


@dataclass
class ExtractionBudget:
    member_count: int = 0
    expanded_bytes: int = 0

    def reserve(self, entries, archive):
        self.member_count += len(entries)
        self.expanded_bytes += sum(entry.file_size for entry in entries)
        if self.member_count > MAX_MEMBERS or self.expanded_bytes > MAX_EXTRACTED_BYTES:
            raise ValueError(f"Archive exceeds cumulative extraction limits: {archive.name}")


def extract_contents(archive, destination, root, budget, nested_records, depth=0):
    destination.mkdir()
    child_zips = []
    seen = set()
    with ZipFile(archive) as bundle:
        entries = bundle.infolist()
        budget.reserve(entries, archive)
        for member in entries:
            path = PurePosixPath(member.filename.replace("\\", "/"))
            parts = path.parts
            if (not parts or path.is_absolute() or ".." in parts
                    or any(WINDOWS_INVALID.intersection(part) or part.rstrip(" .") != part
                           or part.split(".")[0].rstrip().upper() in WINDOWS_RESERVED
                           or any(ord(character) < 32 for character in part) for part in parts)
                    or stat.S_ISLNK(member.external_attr >> 16)):
                raise ValueError(f"Unsafe ZIP entry: {member.filename}")
            key = "/".join(parts).casefold()
            if key in seen or key == ".extraction.json":
                raise ValueError(f"Duplicate or reserved ZIP path: {member.filename}")
            seen.add(key)
            target = destination.joinpath(*parts)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as source, target.open("xb") as sink:
                shutil.copyfileobj(source, sink)
            if target.suffix.casefold() == ".zip":
                child_zips.append(target)
    for child in child_zips:
        if depth >= MAX_NESTED_DEPTH:
            raise ValueError(f"Nested ZIP depth exceeds the limit: {child.relative_to(root)}")
        contents = child.with_name(f"{child.name}.contents")
        if contents.exists():
            raise ValueError(f"Nested ZIP extraction path conflicts with an archive entry: {contents.relative_to(root)}")
        nested_records.append({"zip": child.relative_to(root).as_posix(),
                               "extracted_to": contents.relative_to(root).as_posix()})
        extract_contents(child, contents, root, budget, nested_records, depth + 1)


def extract_archive(archive, output=EXTRACTED):
    archive = Path(archive)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256()
    with archive.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    digest = checksum.hexdigest()
    target = output / archive.stem
    receipt = target / ".extraction.json"
    if target.exists():
        if receipt.is_file() and read_json(receipt)["sha256"] == digest:
            return target
        raise ValueError(f"Choose a fresh extraction directory for changed archive {archive.name}.")
    with tempfile.TemporaryDirectory(prefix=".extract-", dir=output) as temporary:
        staging = Path(temporary) / "data"
        nested = []
        budget = ExtractionBudget()
        extract_contents(archive, staging, staging, budget, nested)
        write_json(staging / ".extraction.json",
                   {"archive": archive.name, "sha256": digest, "nested_archives": nested,
                    "member_count": budget.member_count, "expanded_bytes": budget.expanded_bytes})
        staging.replace(target)
    return target


def extract_datasets(raw=RAW, output=EXTRACTED, archives=()):
    paths = list(archives) or [Path(raw) / name for name in EXPECTED_ARCHIVES]
    missing = [str(path) for path in paths if not Path(path).is_file()]
    if missing:
        raise FileNotFoundError("Missing archives: " + ", ".join(missing))
    return [extract_archive(path, output) for path in paths]
