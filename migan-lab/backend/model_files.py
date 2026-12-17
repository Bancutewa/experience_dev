"""Versioned VideoWipe ONNX release files; verify content before loading."""
import hashlib
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "https://github.com/KKenny0/videowipe/releases/download/v0.1.0/"
FILES = {
    "sttn_encoder.onnx": "52545f5c76d1cf64f522ec8255b7985ddd8ce201cb259e7f89d64ee13b086aa4",
    "sttn_encoder.onnx.data": "774f6e31cf374ab84c404f49b75389b1dfd96ff75bfe0881545f606b04544d55",
    "sttn_transformer.onnx": "e96b4aae5af89376e0c714829a9e43faa6964cec175badc8c339b60a214718e0",
    "sttn_transformer.onnx.data": "c1d4bfa5da9f2956233409135e6a836751e428d19fd9462848061f6301757c75",
    "sttn_decoder.onnx": "1a2231a029118487d476bdc9fe4be2cdb1aeba9e2b8a5516991f545b4ef3fa73",
    "sttn_decoder.onnx.data": "75f94d91ff665803738d618cd941f164bf976a595e420d501b7bf4eed1ce5935",
}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            checksum.update(block)
    return checksum.hexdigest()


def ensure_sttn():
    folder = ROOT / "models" / "sttn-videowipe"
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = folder / name
        if path.is_file() and digest(path) == expected:
            continue
        temporary = path.with_name(name + ".part")
        try:
            with urllib.request.urlopen(RELEASE + name, timeout=120) as response, temporary.open("wb") as stream:
                while block := response.read(1024 * 1024):
                    stream.write(block)
            if digest(temporary) != expected:
                raise RuntimeError(f"SHA-256 không khớp: {name}")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return folder


if __name__ == "__main__":
    print(ensure_sttn())
