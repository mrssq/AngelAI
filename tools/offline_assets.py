"""Download only pinned public weights and runtime. Verify before extracting."""

import hashlib
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1] / ".local/v1"
AI = ROOT / "ai"
AI.mkdir(parents=True, exist_ok=True)
MODEL = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
WEIGHTS = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
RELEASE = "https://github.com/ggml-org/llama.cpp/releases/download/b13171/llama-b13171-bin-win-cpu-x64.zip"
ARCHIVE = "5d91f747a77f5418ba825ec7f6b7a51c31fdbada720a51ad6ba3c3982525fbef"


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(url, dest, size, expected):
    if dest.exists() and checksum(dest) == expected:
        return
    chunks = ROOT / ("chunks-" + dest.name)
    chunks.mkdir(exist_ok=True)
    block = 2**21

    def piece(i):
        path = chunks / str(i)
        end = min(size, i + block) - 1
        if path.exists() and path.stat().st_size == end - i + 1:
            return path
        for attempt in range(10):
            try:
                r = httpx.get(
                    url,
                    headers={
                        "Range": f"bytes={i}-{end}",
                        "Accept-Encoding": "identity",
                    },
                    timeout=60,
                    follow_redirects=True,
                )
                if (
                    r.status_code == 206
                    and len(r.content) == end - i + 1
                    and r.headers.get("content-range", "").startswith(
                        f"bytes {i}-{end}/"
                    )
                ):
                    path.write_bytes(r.content)
                    return path
                if attempt == 0:
                    print("HTTP", r.status_code, i, len(r.content), flush=True)
            except httpx.HTTPError:
                pass
            time.sleep(min(10, 1 + attempt))
        raise RuntimeError("Chunk failed " + str(i))

    with (
        ThreadPoolExecutor(max_workers=6) as pool,
        dest.with_suffix(".part").open("wb") as f,
    ):
        for idx, path in enumerate(pool.map(piece, range(0, size, block))):
            f.write(path.read_bytes())
            if idx % 25 == 0:
                print(dest.name, round(100 * f.tell() / size, 1), flush=True)
    if checksum(dest.with_suffix(".part")) != expected:
        raise RuntimeError("checksum")
    dest.with_suffix(".part").replace(dest)
    print("verified", dest.name, flush=True)


def runtime():
    dest = ROOT / "llama.zip"
    download(RELEASE, dest, 25741203, ARCHIVE)
    with zipfile.ZipFile(dest) as z:
        for n in z.namelist():
            if (
                n.lower().endswith(".dll")
                or n.endswith("llama-server.exe")
                or "license" in n.lower()
            ):
                (AI / Path(n).name).write_bytes(z.read(n))


def weights():
    download(
        "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/"
        + MODEL,
        AI / MODEL,
        1117320736,
        WEIGHTS,
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as p:
        jobs = [p.submit(task) for task in [runtime, weights]]
        for job in jobs:
            job.result()
