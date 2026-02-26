from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import json
import sys
import asyncio
from pathlib import Path
from urllib.parse import urlparse

app = FastAPI()

BACKEND_DIR = Path(__file__).resolve().parent
LIGHTHOUSE_CLI_PATH = BACKEND_DIR / "node_modules" / "lighthouse" / "cli" / "index.js"

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

@app.get("/")
def read_root():
    return {"Hello": "World"}

async def run_lighthouse(url: str, form_factor: str):
    if not LIGHTHOUSE_CLI_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=(
                "Lighthouse CLI not found. Install backend dependencies with "
                "`npm install` in the backend directory."
            ),
        )

    if form_factor == "desktop":
        device_flags = ["--preset=desktop"]
    else:
        device_flags = ["--preset=perf"]

    command = [
        "node",
        str(LIGHTHOUSE_CLI_PATH),
        url,
        "--output=json",
        "--quiet",
        "--chrome-flags=--headless --no-sandbox --disable-dev-shm-usage --disable-gpu --disable-software-rasterizer",
        "--chrome-path=/usr/bin/chromium",
        *device_flags,
    ]
    try:
        process = await asyncio.to_thread(
            subprocess.run,
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(BACKEND_DIR),
            check=False,
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="`node` executable was not found. Install Node.js and ensure it is in PATH.",
        )

    stdout, stderr = process.stdout, process.stderr

    if process.returncode != 0:
        error_message = stderr.decode('utf-8') or stdout.decode('utf-8')
        print(f"Lighthouse ({form_factor}) failed for url: {url}", file=sys.stderr)
        print(f"Return code: {process.returncode}", file=sys.stderr)
        print(f"Stderr: {error_message}", file=sys.stderr)
        # Still try to parse stdout for a report
        if stdout:
            try:
                return json.loads(stdout)
            except json.JSONDecodeError:
                raise HTTPException(status_code=500, detail=f"Lighthouse ({form_factor}) failed: {error_message}")
        raise HTTPException(status_code=500, detail=f"Lighthouse ({form_factor}) failed: {error_message}")


    if not stdout:
        error_message = stderr.decode('utf-8') or "Lighthouse returned an empty response."
        print(f"Lighthouse returned an empty response for url: {url}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"Lighthouse ({form_factor}) failed: {error_message}")

    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Failed to parse Lighthouse ({form_factor}) JSON output.")


@app.get("/api/speedtest")
async def speed_test(url: str):
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

    try:
        mobile_task = run_lighthouse(url, "mobile")
        desktop_task = run_lighthouse(url, "desktop")

        mobile_report, desktop_report = await asyncio.gather(
            mobile_task,
            desktop_task
        )

        return {"mobile": mobile_report, "desktop": desktop_report}

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"An unexpected error occurred: {repr(e)}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {repr(e)}")
