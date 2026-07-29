from __future__ import annotations

import logging
import re
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from fastapi import HTTPException

from app.core.settings import get_settings
from app.db.postgres import session_scope
from app.db.models import DocumentImage, SystemConfig
from sqlalchemy import select

logger = logging.getLogger(__name__)


def get_lsky_api_url() -> str:
    """获取 Lsky Pro API URL"""
    from app.services.config_service import get_config
    return get_config('LSKY_API_URL') or 'http://10.50.1.72:8089/api/v1'


def get_lsky_token() -> str:
    """获取 Lsky Pro API Token"""
    from app.services.config_service import get_config
    token = get_config('LSKY_API_TOKEN')
    if not token:
        raise HTTPException(status_code=500, detail="LSKY_API_TOKEN 未配置，请在系统管理中配置")
    return token


def upload_to_lsky(file_path: Path) -> dict:
    """上传图片到 Lsky Pro 图床"""
    token = get_lsky_token()
    api_url = get_lsky_api_url()
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/json',
    }
    
    with file_path.open('rb') as f:
        files = {'file': (file_path.name, f, 'image/jpeg')}
        with httpx.Client(timeout=60) as client:
            response = client.post(
                f'{api_url}/upload',
                headers=headers,
                files=files,
            )
            response.raise_for_status()
            result = response.json()
    
    if not result.get('status'):
        raise HTTPException(status_code=502, detail=f"Lsky Pro 上传失败: {result.get('message', '未知错误')}")
    
    data = result.get('data', {})
    return {
        'key': data.get('key'),
        'url': data.get('links', {}).get('url'),
        'name': data.get('name'),
        'origin_name': data.get('origin_name'),
    }


def delete_from_lsky(image_key: str) -> None:
    """从 Lsky Pro 图床删除图片"""
    token = get_lsky_token()
    api_url = get_lsky_api_url()
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/json',
    }
    
    with httpx.Client(timeout=30) as client:
        response = client.delete(
            f'{api_url}/images/{image_key}',
            headers=headers,
        )
        # 图片可能已被删除，忽略 404 错误
        if response.status_code != 404:
            response.raise_for_status()


def save_document_image(document_id: UUID, image_key: str, image_url: str, image_name: str) -> None:
    """保存文档图片关联到数据库"""
    with session_scope() as session:
        image = DocumentImage(
            document_id=document_id,
            image_key=image_key,
            image_url=image_url,
            image_name=image_name,
        )
        session.add(image)


def get_document_images(document_id: UUID) -> list[dict]:
    """获取文档关联的所有图片"""
    with session_scope() as session:
        images = session.execute(
            select(DocumentImage).where(DocumentImage.document_id == document_id)
        ).scalars().all()
        return [
            {
                'id': str(img.id),
                'image_key': img.image_key,
                'image_url': img.image_url,
                'image_name': img.image_name,
            }
            for img in images
        ]


def delete_document_images(document_id: UUID) -> None:
    """删除文档关联的所有图床图片"""
    with session_scope() as session:
        images = session.execute(
            select(DocumentImage).where(DocumentImage.document_id == document_id)
        ).scalars().all()
        
        for image in images:
            try:
                delete_from_lsky(image.image_key)
            except Exception as e:
                # 记录错误但继续删除其他图片
                logger.warning("Failed to delete image %s from Lsky: %s", image.image_key, e)
        
        # 删除数据库记录
        for image in images:
            session.delete(image)


def extract_images_from_markdown(content: str) -> list[str]:
    """从 Markdown 内容中提取图片引用"""
    # 匹配 ![alt](path) 格式
    pattern = r'!\[.*?\]\((.*?)\)'
    matches = re.findall(pattern, content)
    return matches


def process_document_images(
    document_id: UUID,
    schema_name: str,
    content: str,
    upload_dir: Path,
    space_id: UUID,
) -> None:
    """处理文档中的图片：提取、上传到图床、保存关联"""
    image_refs = extract_images_from_markdown(content)
    if not image_refs:
        logger.info("[Image Processing] No image references found in document %s", document_id)
        return
    
    logger.info("[Image Processing] Found %s image references in document %s", len(image_refs), document_id)
    logger.info("[Image Processing] Upload directory: %s", upload_dir)
    
    # 检查 Lsky Token 是否配置
    try:
        token = get_lsky_token()
        logger.info("[Image Processing] Lsky Token: %s", 'configured' if token else 'not configured')
    except Exception as e:
        logger.warning("[Image Processing] Lsky Token not configured: %s", e)
        return
    
    uploaded_images = {}
    
    for image_ref in image_refs:
        logger.info("[Image Processing] Processing image reference: %s", image_ref)
        
        # 如果是相对路径，尝试从上传目录读取
        if not image_ref.startswith(('http://', 'https://')):
            # 处理路径：images/xxx.jpg -> 上传目录/images/xxx.jpg
            if image_ref.startswith('images/'):
                image_path = upload_dir / image_ref
            else:
                image_path = upload_dir / 'images' / Path(image_ref).name
            
            logger.info("[Image Processing] Looking for image at: %s", image_path)
            logger.info("[Image Processing] File exists: %s", image_path.exists())
            
            if image_path.exists() and image_path.is_file():
                try:
                    # 上传到图床
                    logger.info("[Image Processing] Uploading %s to Lsky...", image_path.name)
                    result = upload_to_lsky(image_path)
                    image_key = result['key']
                    image_url = result['url']
                    image_name = result.get('origin_name', Path(image_ref).name)
                    
                    logger.info("[Image Processing] Uploaded successfully: %s", image_url)
                    
                    # 保存关联
                    save_document_image(document_id, image_key, image_url, image_name)
                    
                    # 记录替换映射
                    uploaded_images[image_ref] = image_url
                except Exception as e:
                    logger.error("[Image Processing] Error uploading image %s: %s", image_ref, e)
                    import traceback
                    traceback.print_exc()
            else:
                logger.warning("[Image Processing] Image file not found: %s", image_path)
    
    # 如果有图片上传成功，更新 chunks 中的图片引用
    if uploaded_images:
        from app.db.postgres import build_tenant_metadata
        metadata = build_tenant_metadata(schema_name)
        chunks_table = metadata.tables[f"{schema_name}.chunks"]
        
        with session_scope() as session:
            from sqlalchemy import update
            chunks = session.execute(
                select(chunks_table).where(chunks_table.c.document_id == document_id)
            ).mappings().all()
            
            for chunk in chunks:
                content = chunk['content']
                new_content = content
                for old_ref, new_url in uploaded_images.items():
                    new_content = new_content.replace(old_ref, new_url)
                
                if new_content != content:
                    session.execute(
                        update(chunks_table)
                        .where(chunks_table.c.id == chunk['id'])
                        .values(content=new_content)
                    )
