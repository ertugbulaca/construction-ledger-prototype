from __future__ import annotations

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Site, User
from app.schemas import AuditLogOut
from app.security import get_current_user


router = APIRouter(prefix="/api/sites/{site_id}/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=List[AuditLogOut])
def list_site_audit_logs(
    site_id: int,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")

    logs = (
        db.query(AuditLog)
        .filter(AuditLog.site_id == site_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .all()
    )
    out: List[AuditLogOut] = []
    for lg in logs:
        parsed_details = None
        if lg.details_json:
            try:
                parsed_details = json.loads(lg.details_json)
            except json.JSONDecodeError:
                parsed_details = None
        out.append(
            AuditLogOut(
                id=lg.id,
                site_id=lg.site_id,
                user_name=lg.user_name,
                action=lg.action,
                entity_type=lg.entity_type,
                entity_id=lg.entity_id,
                summary=lg.summary,
                details=parsed_details,
                created_at=lg.created_at,
            )
        )
    return out
