from __future__ import annotations

import io
import logging
import time
import zipfile
from pathlib import Path

import httpx
from fastapi import HTTPException

from app.services.config_service import get_config_or_raise, get_config
from app.core.settings import get_settings

logger = logging.getLogger(__name__)


SUPPORTED_MINERU_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".jp2",
    ".webp",
    ".gif",
    ".bmp",
}


def should_use_mineru(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_MINERU_EXTENSIONS


def _get_mineru_config() -> dict:
    """从数据库获取 MinerU 配置"""
    api_key = get_config_or_raise("MINERU_API_KEY", "MinerU API Key 未配置，请在系统管理中配置")
    api_url = get_config_or_raise("MINERU_API_URL", "MinerU API URL 未配置，请在系统管理中配置")
    model_version = get_config_or_raise("MINERU_MODEL_VERSION", "MinerU 模型版本未配置，请在系统管理中配置")
    language = get_config_or_raise("MINERU_LANGUAGE", "MinerU 文档语言未配置，请在系统管理中配置")
    
    settings = get_settings()
    return {
        "api_key": api_key,
        "api_url": api_url,
        "model_version": model_version,
        "language": language,
        "poll_interval": settings.mineru_poll_interval_seconds,
        "poll_timeout": settings.mineru_poll_timeout_seconds,
    }


def parse_file(file_path: Path) -> str:
    """解析文件并返回 markdown 内容"""
    config = _get_mineru_config()

    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }
    payload = {
        "files": [{"name": file_path.name, "is_ocr": True, "data_id": file_path.stem}],
        "model_version": config["model_version"],
        "language": config["language"],
        "enable_table": True,
        "enable_formula": True,
    }

    with httpx.Client(timeout=120) as client:
        response = client.post(f"{config['api_url']}/file-urls/batch", headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
        if body.get("code") != 0:
            raise HTTPException(status_code=502, detail=f"MinerU apply upload url failed: {body.get('msg', 'unknown error')}")

        batch_id = body["data"]["batch_id"]
        upload_url = body["data"]["file_urls"][0]
        with file_path.open("rb") as handle:
            upload_response = client.put(upload_url, content=handle.read())
        upload_response.raise_for_status()

        deadline = time.time() + config["poll_timeout"]
        result_url = f"{config['api_url']}/extract-results/batch/{batch_id}"
        while time.time() < deadline:
            poll_response = client.get(result_url, headers=headers)
            poll_response.raise_for_status()
            result = poll_response.json()
            if result.get("code") != 0:
                raise HTTPException(status_code=502, detail=f"MinerU poll failed: {result.get('msg', 'unknown error')}")
            extract_results = result.get("data", {}).get("extract_result", [])
            if not extract_results:
                time.sleep(config["poll_interval"])
                continue
            item = extract_results[0]
            state = item.get("state")
            if state == "done":
                # 保存到文件所在目录的 parsed 子目录
                output_dir = file_path.parent / "parsed"
                return _download_and_extract_zip(client, item["full_zip_url"], output_dir, file_path.stem)
            if state == "failed":
                raise HTTPException(status_code=502, detail=f"MinerU parse failed: {item.get('err_msg', 'unknown error')}")
            time.sleep(config["poll_interval"])

    raise HTTPException(status_code=504, detail="MinerU parse timed out")


def _download_and_extract_zip(client: httpx.Client, zip_url: str, output_dir: Path, file_stem: str) -> str:
    """下载 ZIP 包并完整提取所有文件"""
    response = client.get(zip_url)
    response.raise_for_status()
    
    # 保存原始 ZIP 文件
    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / f"{file_stem}.zip"
    zip_path.write_bytes(response.content)
    logger.info("[MinerU] Saved ZIP: %s", zip_path)
    
    markdown_content = None
    extracted_files = []
    
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        file_list = archive.namelist()
        logger.info("[MinerU] ZIP contains %s files", len(file_list))
        
        # 提取所有文件
        for name in file_list:
            if name.endswith('/'):
                continue
            
            # 保持目录结构
            file_path = output_dir / name
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_data = archive.read(name)
            file_path.write_bytes(file_data)
            extracted_files.append(name)
            
            # 记录 markdown 内容
            if name.endswith("full.md"):
                markdown_content = file_data.decode("utf-8")
            
            logger.info("[MinerU] Extracted: %s (%s bytes)", name, len(file_data))
    
    if markdown_content is None:
        raise HTTPException(status_code=502, detail="MinerU result package does not contain full.md")
    
    logger.info("[MinerU] Total extracted: %s files", len(extracted_files))
    logger.info("[MinerU] Output directory: %s", output_dir)
    
    return markdown_content


def get_parsed_dir(file_path: Path) -> Path:
    """获取解析输出目录"""
    return file_path.parent / "parsed"


def get_images_dir(file_path: Path) -> Path:
    """获取图片目录（从解析结果中）"""
    parsed_dir = get_parsed_dir(file_path)
    return parsed_dir / "images"
