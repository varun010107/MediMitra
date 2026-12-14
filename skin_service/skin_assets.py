"""Install the release files named by the pinned 224 px model selection."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.error import HTTPError
from urllib.request import urlopen

RELEASE = "https://github.com/varun010107/TrustSkin-AI/releases/download/improve-study-v1"
ROOT = Path(__file__).resolve().parents[1] / "TrustSkin-AI"


def verify(path, digest):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA256 mismatch for {path}. Check the improve-study-v1 release.")


def install(root, source=None):
    selection = json.loads((root / "improve_model_selection.json").read_text())
    if selection["model"] != "cnxt_strong" or selection["image_size"] != 224:
        raise ValueError("Expected the cnxt_strong 224 px selection. Check the submodule revision.")
    for key in ("checkpoint", "validation_logits"):
        target = root / selection[key]
        name = "cnxt_strong_" + target.name
        digest = selection[key + "_sha256"]
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as temp:
                staged = Path(temp) / name
                if source:
                    shutil.copyfile(source / name, staged)
                else:
                    print("Downloading", name, flush=True)
                    try:
                        with urlopen(f"{RELEASE}/{name}", timeout=180) as response, staged.open("wb") as out:
                            shutil.copyfileobj(response, out)
                    except HTTPError as exc:
                        if exc.code not in (401, 403, 404) or not shutil.which("gh"):
                            raise SystemExit(f"Release download failed ({exc.code}). See README for --from-dir setup.") from exc
                        subprocess.run([
                            "gh", "release", "download", "improve-study-v1",
                            "--repo", "varun010107/TrustSkin-AI", "--pattern", name, "--dir", temp,
                        ], check=True)
                verify(staged, digest)
                staged.replace(target)
        verify(target, digest)
        print("Verified", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--from-dir", type=Path, help="Local folder containing both release assets")
    args = parser.parse_args()
    install(args.root, args.from_dir)
