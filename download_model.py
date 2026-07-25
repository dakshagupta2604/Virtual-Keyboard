"""Downloads the MediaPipe HandLandmarker model file if not already present.

Run this script directly to pre-fetch the model:

    python download_model.py

`virtual_keyboard.py` also calls this automatically on startup, so once
the model has been downloaded a single time, the application runs fully
offline from then on.
"""
import os
import sys
import urllib.request

import config


def download_model(url: str = config.MODEL_URL, dest_path: str = config.MODEL_PATH) -> None:
    """Downloads the hand_landmarker.task model to `dest_path`.

    Safe to call repeatedly: if the file already exists (and is non-empty)
    it is left untouched and no network request is made.

    Args:
        url: Source URL of the .task model file.
        dest_path: Local filesystem path to save the model to.

    Raises:
        Exception: Re-raises any download error after printing guidance
            for manually placing the model file.
    """
    dest_dir = os.path.dirname(dest_path)
    if dest_dir and not os.path.isdir(dest_dir):
        os.makedirs(dest_dir, exist_ok=True)

    if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
        print(f"[OK] Model already exists at '{dest_path}'. Skipping download.")
        return

    print(f"[INFO] Downloading hand landmarker model from:\n  {url}")

    def _progress(block_num: int, block_size: int, total_size: int) -> None:
        if total_size <= 0:
            return
        downloaded = block_num * block_size
        pct = min(100, downloaded * 100 // total_size)
        sys.stdout.write(f"\r[INFO] Downloading... {pct}%")
        sys.stdout.flush()

    try:
        urllib.request.urlretrieve(url, dest_path, reporthook=_progress)
        print(f"\n[OK] Model saved to '{dest_path}'.")
    except Exception as exc:
        print(f"\n[ERROR] Failed to download model: {exc}")
        print(
            "Please check your internet connection, or manually download "
            f"the file from:\n  {url}\nand save it as:\n  {dest_path}"
        )
        raise


if __name__ == "__main__":
    download_model()
