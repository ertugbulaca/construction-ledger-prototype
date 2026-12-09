from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog, User


def record_audit(
    db: Session,
    user: User,
    action: str,
    entity_type: str,
    summary: str,
    site_id: Optional[int] = None,
    entity_id: Optional[Any] = None,
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    log = AuditLog(
        site_id=site_id,
        user_id=user.id,
        user_name=user.name,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        summary=summary,
        details_json=json.dumps(details, ensure_ascii=False, default=str) if details else None,
    )
    db.add(log)
    return log
