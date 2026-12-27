from pathlib import Path
import shutil
import sys

def prune(root: Path) -> int:
    removed = 0
    for folder in list(root.rglob("msgs")):
        if not folder.is_dir():
            continue
        for item in folder.iterdir():
            if item.is_file() and not item.name.casefold().startswith("en"):
                item.unlink()
                removed += 1
    for folder in list(root.rglob("tzdata")):
        if folder.is_dir():
            shutil.rmtree(folder, ignore_errors=True)
            removed += 1
    return removed

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prune_python_data.py <application folder>")
    app = Path(sys.argv[1]).resolve()
    if not app.is_dir():
        raise SystemExit(f"Application folder not found: {app}")
    print(f"Removed unused locale/timezone data: {prune(app)}")
