"""Run locally with python3 app.py Ada or invoke with {"name": "Ada"}."""
import json
import sys

try:
    from release import REVISION
except ModuleNotFoundError:
    REVISION = "local"


def handler(event, context):
    name = event.get("name", "World") if isinstance(event, dict) else None
    if not isinstance(name, str) or not name.strip():
        return {"error": "Provide a non-empty name."}
    return {"message": f"Hello, {name.strip()}!", "revision": REVISION}


if __name__ == "__main__":
    print(json.dumps(handler({"name": sys.argv[1]} if len(sys.argv) > 1 else {}, None)))
