from collections import Counter
from pathlib import Path, PurePosixPath
from shutil import disk_usage
from zipfile import BadZipFile, ZipFile

from config.config import IMAGE_EXTENSIONS, RAW, REPORTS
from config.io import write_json

METADATA_EXTENSIONS = {".csv", ".xml", ".json", ".xlsx", ".zip", ".tsv", ".yaml", ".yml", ".txt"}


def archive_inventory(raw=RAW, output=REPORTS / "dataset-intake.json"):
    """Read ZIP indexes while archives are being staged, without extracting them."""
    raw = Path(raw).resolve()
    outcome = {"method": "ZIP directory entries",
               "verification_scope": "Archive structure, stored entry sizes and filenames",
               "free_bytes": disk_usage(raw).free, "archives": []}
    for archive in sorted(raw.glob("*.zip")):
        row = {"archive": archive.name}
        try:
            row["bytes_on_disk"] = archive.stat().st_size
            with ZipFile(archive) as bundle:
                members = [entry for entry in bundle.infolist() if not entry.is_dir()]
            directories, extensions, top_level = Counter(), Counter(), Counter()
            metadata = []
            for entry in members:
                path = PurePosixPath(entry.filename.replace("\\", "/"))
                suffix = path.suffix.casefold()
                if path.parts:
                    top_level[path.parts[0]] += 1
                if suffix in IMAGE_EXTENSIONS:
                    extensions[suffix] += 1
                    directories[path.parent.as_posix()] += 1
                elif suffix in METADATA_EXTENSIONS:
                    metadata.append(path.as_posix())
            row.update(status="central_directory_readable", file_entries=len(members),
                       uncompressed_bytes=sum(member.file_size for member in members),
                       image_extension_entries=sum(extensions.values()), extension_counts=dict(extensions),
                       image_directory_count=len(directories),
                       largest_image_directories=dict(directories.most_common(30)),
                       top_level_entries=dict(top_level.most_common(30)),
                       potential_annotations_or_nested_archives=metadata[:60])
        except (BadZipFile, OSError) as error:
            row.update(status="central_directory_unavailable", error=str(error))
        outcome["archives"].append(row)
    write_json(output, outcome)
    return outcome
