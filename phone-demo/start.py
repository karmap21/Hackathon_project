"""Start the Cloudflare Quick Tunnel for the running VendorCredit Windows demo."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import Request, urlopen


ORIGIN = "http://127.0.0.1:8501"
RELEASE = "https://api.github.com/repos/cloudflare/cloudflared/releases/latest"
ASSET = "cloudflared-windows-amd64.exe"


def check_public_url(url):
    for attempt in range(12):
        try:
            with urlopen(url + "/_stcore/health", timeout=5) as response:
                if response.status == 200 and response.read().strip() == b"ok":
                    print(f"\nPHONE LINK READY: {url}\n", flush=True)
                    return
        except OSError:
            pass
        if attempt < 11:
            time.sleep(3)
    print("The public health check could not confirm the link. Check the tunnel messages above.", flush=True)


def file_digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def tunnel_client():
    installed = shutil.which("cloudflared.exe")
    if installed:
        return installed

    print("Checking Cloudflare's official Windows release...")
    request = Request(RELEASE, headers={"User-Agent": "VendorCredit-demo"})
    with urlopen(request, timeout=20) as response:
        release = json.load(response)
    asset = next((item for item in release["assets"] if item["name"] == ASSET), None)
    if not asset:
        raise RuntimeError("Cloudflare's release has no Windows x64 client.")
    digest = (asset.get("digest") or "").removeprefix("sha256:")
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise RuntimeError("The release did not provide a SHA-256 checksum.")
    cache = Path(os.environ["LOCALAPPDATA"]) / "VendorCredit" / "cloudflared"
    cache.mkdir(parents=True, exist_ok=True)
    client = cache / f"cloudflared-{digest[:16]}.exe"
    if client.is_file() and file_digest(client) == digest:
        return str(client)

    print("Downloading and verifying cloudflared...")
    with tempfile.NamedTemporaryFile(dir=cache, suffix=".part", delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        with urlopen(asset["browser_download_url"], timeout=90) as response, pending.open("wb") as target:
            shutil.copyfileobj(response, target)
        if file_digest(pending) != digest:
            raise RuntimeError("The download did not match the release checksum.")
        os.replace(pending, client)
    finally:
        pending.unlink(missing_ok=True)
    return str(client)


def main():
    with urlopen(ORIGIN + "/_stcore/health", timeout=5) as response:
        if response.read().strip() != b"ok":
            raise RuntimeError("Start the VendorCredit app on port 8501 first.")
    command = [tunnel_client(), "tunnel", "--url", ORIGIN]
    print("Open the https://...trycloudflare.com URL printed below on your phone.")
    print("Keep this window open and the laptop awake during the demo. Ctrl+C stops sharing.\n")
    announced = set()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace") as tunnel:
        try:
            for line in tunnel.stdout:
                print(line, end="", flush=True)
                match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                if match and match[0] not in announced:
                    announced.add(match[0])
                    threading.Thread(target=check_public_url, args=(match[0],), daemon=True).start()
        except KeyboardInterrupt:
            tunnel.terminate()
        return tunnel.wait()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Could not start the phone demo: {error}", file=sys.stderr)
        sys.exit(1)
