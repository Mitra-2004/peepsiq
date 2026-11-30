"""Check required Python distributions before running the local demo."""
from importlib.metadata import PackageNotFoundError, version

def main():
    missing = []
    for name in ("fastapi", "uvicorn", "python-multipart", "openpyxl"):
        try:
            print(f"{name}: {version(name)}")
        except PackageNotFoundError:
            missing.append(name)
    if missing:
        raise SystemExit("Missing dependencies: " + ", ".join(missing))

if __name__ == "__main__":
    main()
