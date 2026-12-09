from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Site, User
from app.schemas import CustomerOut
from app.security import get_current_user
from app.services.finance import build_site_customers


router = APIRouter(prefix="/api/sites/{site_id}/customers", tags=["Customers"])


@router.get("", response_model=List[CustomerOut])
def list_customers(
    site_id: int,
    search: Optional[str] = Query(default=""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")
    return build_site_customers(db, site, search=search or "")
