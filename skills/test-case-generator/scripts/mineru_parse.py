from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

import httpx


SCRIPT_DIR = Path(__file__).resolve().parent
ENV_FILE = SCRIPT_DIR / ".env"

SUPPORTED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".ppt", ".pptx",
    ".xls", ".xlsx", ".png", ".jpg", ".jpeg",
    ".jp2", ".webp", ".gif", ".bmp",
}


def load_env_file(file_path: Path) -> None:
    if not file_path.exists():
        return
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


load_env_file(ENV_FILE)


DEFAULT_API_URL = os.getenv("MINERU_API_URL", "https://mineru.net/api/v4")
DEFAULT_API_KEY = os.getenv("MINERU_API_KEY", "")
DEFAULT_MODEL_VERSION = os.getenv("MINERU_MODEL_VERSION", "vlm")
DEFAULT_LANGUAGE = os.getenv("MINERU_LANGUAGE", "ch")


def parse_file(
    file_path: Path,
    api_url: str,
    api_key: str,
    model_version: str,
    language: str,
    poll_interval: float = 2.0,
    poll_timeout: int = 300,
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "files": [{"name": file_path.name, "is_ocr": True, "data_id": file_path.stem}],
        "model_version": model_version,
        "language": language,
        "enable_table": True,
        "enable_formula": True,
    }

    with httpx.Client(timeout=120) as client:
        response = client.post(f"{api_url}/file-urls/batch", headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
        if body.get("code") != 0:
            raise RuntimeError(f"MinerU apply upload url failed: {body.get('msg', 'unknown error')}")

        batch_id = body["data"]["batch_id"]
        upload_url = body["data"]["file_urls"][0]
        with file_path.open("rb") as handle:
            upload_response = client.put(upload_url, content=handle.read())
        upload_response.raise_for_status()

        deadline = time.time() + poll_timeout
        result_url = f"{api_url}/extract-results/batch/{batch_id}"
        while time.time() < deadline:
            poll_response = client.get(result_url, headers=headers)
            poll_response.raise_for_status()
            result = poll_response.json()
            if result.get("code") != 0:
                raise RuntimeError(f"MinerU poll failed: {result.get('msg', 'unknown error')}")
            extract_results = result.get("data", {}).get("extract_result", [])
            if not extract_results:
                time.sleep(poll_interval)
                continue
            item = extract_results[0]
            state = item.get("state")
            if state == "done":
                return _download_and_extract_markdown(client, item["full_zip_url"])
            if state == "failed":
                raise RuntimeError(f"MinerU parse failed: {item.get('err_msg', 'unknown error')}")
            time.sleep(poll_interval)

    raise RuntimeError("MinerU parse timed out")


def _download_and_extract_markdown(client: httpx.Client, zip_url: str) -> str:
    response = client.get(zip_url)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        for name in archive.namelist():
            if name.endswith("full.md"):
                return archive.read(name).decode("utf-8")
    raise RuntimeError("MinerU result package does not contain full.md")


def dump_json(payload: object) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse a document to markdown using MinerU")
    parser.add_argument("file", help="Path to the document file")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help="MinerU API URL")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="MinerU API key")
    parser.add_argument("--model-version", default=DEFAULT_MODEL_VERSION, help="MinerU model version")
    parser.add_argument("--language", default=DEFAULT_LANGUAGE, help="Document language")
    parser.add_argument("--poll-timeout", type=int, default=300, help="Poll timeout in seconds")
    parser.add_argument("--output", help="Write markdown to file instead of stdout")

    args = parser.parse_args()
    file_path = Path(args.file).resolve()

    if not file_path.exists():
        raise SystemExit(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise SystemExit(f"Unsupported file type: {suffix}. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")

    if not args.api_key:
        raise SystemExit("Missing MINERU_API_KEY. Set it in .env or pass --api-key")

    markdown = parse_file(
        file_path,
        api_url=args.api_url,
        api_key=args.api_key,
        model_version=args.model_version,
        language=args.language,
        poll_timeout=args.poll_timeout,
    )

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding="utf-8")
        dump_json({"status": "ok", "file": str(file_path), "output": str(output_path), "chars": len(markdown)})
    else:
        sys.stdout.write(markdown)


if __name__ == "__main__":
    main()
