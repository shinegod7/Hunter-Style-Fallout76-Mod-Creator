from pathlib import Path, PurePosixPath
import sys
import zipfile

def expand_base_library(app_root: Path) -> int:
    archives = list(app_root.rglob("base_library.zip"))
    if len(archives) > 1:
        raise RuntimeError(f"Expected at most one base_library.zip, found {len(archives)}.")
    extracted = 0
    if archives:
        archive = archives[0]
        destination_root = archive.parent
        with zipfile.ZipFile(archive, "r") as source:
            bad = source.testzip()
            if bad:
                raise RuntimeError(f"base_library.zip is damaged at: {bad}")
            for info in source.infolist():
                name = PurePosixPath(info.filename)
                if name.is_absolute() or ".." in name.parts:
                    raise RuntimeError(f"Unsafe path inside base_library.zip: {info.filename}")
                if not name.parts:
                    continue
                target = destination_root.joinpath(*name.parts)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read(info))
                extracted += 1
        archive.unlink()
    forbidden = {".zip", ".7z", ".rar", ".pyz", ".tar", ".gz", ".bz2", ".xz", ".cab", ".iso"}
    remaining = [
        path for path in app_root.rglob("*")
        if path.is_file() and path.suffix.casefold() in forbidden
    ]
    if remaining:
        paths = "\n".join(str(path.relative_to(app_root)) for path in remaining)
        raise RuntimeError("Nested archives remain:\n" + paths)
    return extracted

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: expand_base_library.py <application folder>")
    folder = Path(sys.argv[1]).resolve()
    if not folder.is_dir():
        raise SystemExit(f"Application folder not found: {folder}")
    try:
        count = expand_base_library(folder)
    except Exception as exc:
        raise SystemExit(f"Archive expansion failed: {exc}")
    print(f"Expanded {count} base-library modules. No nested archives remain.")
