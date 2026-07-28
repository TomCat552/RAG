from __future__ import annotations

import time
from uuid import UUID

from app.core.settings import get_settings
from app.db.redis import enqueue_document_task, pop_document_task, set_document_progress
from app.services.document_service import mark_document_failed, process_document_task


def run_worker() -> None:
    settings = get_settings()
    print(f"Worker started, polling every {settings.worker_poll_timeout_seconds}s...")
    
    while True:
        try:
            task = pop_document_task(settings.worker_poll_timeout_seconds)
            if not task:
                continue
                
            document_id = UUID(task["document_id"])
            space_id = UUID(task["space_id"])
            attempt = int(task.get("attempt", 1))
            max_attempts = settings.document_task_max_retries + 1
            
            print(f"Processing document {document_id} (attempt {attempt}/{max_attempts})")
            
            set_document_progress(
                str(document_id),
                {
                    "stage": "RUNNING",
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                    "message": f"第 {attempt} 次处理开始",
                    "last_error": None,
                },
            )
            
            start_time = time.time()
            process_document_task(
                document_id=document_id,
                space_id=space_id,
                schema_name=task["schema_name"],
                file_path=task["file_path"],
                filename=task["filename"],
            )
            elapsed = time.time() - start_time
            print(f"Document {document_id} processed in {elapsed:.2f}s")
            
        except Exception as exc:
            if 'document_id' in dir() and 'attempt' in dir():
                if attempt < max_attempts:
                    print(f"Document {document_id} failed, retrying ({attempt}/{max_attempts}): {exc}")
                    set_document_progress(
                        str(document_id),
                        {
                            "stage": "RETRYING",
                            "attempt": attempt,
                            "max_attempts": max_attempts,
                            "message": f"处理失败，准备第 {attempt + 1} 次重试",
                            "last_error": str(exc),
                        },
                    )
                    retry_payload = dict(task)
                    retry_payload["attempt"] = attempt + 1
                    enqueue_document_task(retry_payload)
                    continue

                print(f"Document {document_id} failed permanently: {exc}")
                set_document_progress(
                    str(document_id),
                    {
                        "stage": "FAILED",
                        "attempt": attempt,
                        "max_attempts": max_attempts,
                        "message": "重试次数已耗尽",
                        "last_error": str(exc),
                    },
                )
                mark_document_failed(document_id=document_id, space_id=space_id)
            else:
                print(f"Worker error: {exc}")
                time.sleep(1)
