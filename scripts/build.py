"""Build a small Lambda archive and test the actual packaged handler."""
import os
from pathlib import Path
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
archive = root / "dist" / "function.zip"
archive.parent.mkdir(exist_ok=True)
revision = os.environ.get("GITHUB_SHA", "local")
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
    bundle.write(root / "app.py", "index.py")
    bundle.writestr("release.py", f"REVISION = {revision!r}\n")

subprocess.run([sys.executable, "-I", "-c", """
import sys
sys.path.insert(0, sys.argv[1])
from index import handler
assert handler({"name": "CI"}, None) == {"message": "Hello, CI!", "revision": sys.argv[2]}
""", str(archive), revision], check=True)
print(f"Verified {archive.name} at {revision}")
