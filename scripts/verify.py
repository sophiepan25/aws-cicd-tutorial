"""Check both the Lambda invocation metadata and the deployed response."""
import json
import sys
from pathlib import Path


def verify(metadata, response, revision):
    if metadata.get("StatusCode") != 200 or "FunctionError" in metadata:
        raise ValueError(f"Lambda invocation failed: {metadata}")
    expected = {"message": "Hello, CI!", "revision": revision}
    if response != expected:
        raise ValueError(f"Expected {expected}, received {response}")


if __name__ == "__main__":
    verify(json.loads(Path("dist/metadata.json").read_text()),
           json.loads(Path("dist/response.json").read_text()), sys.argv[1])
    print("Verified deployed revision", sys.argv[1])
