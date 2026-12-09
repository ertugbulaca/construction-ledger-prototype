from __future__ import annotations

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BankStatement, Site, User
from app.schemas import SiteCreate, SiteOut, SiteUpdate
from app.security import get_current_user, require_permission
from app.services.audit import record_audit
from app.services.finance import compute_site_summary


router = APIRouter(prefix="/api/sites", tags=["Sites"])


def serialize_site(db: Session, site: Site, include_summary: bool = True) -> SiteOut:
    return SiteOut(
        id=site.id,
        name=site.name,
        display_label=site.display_label or site.name,
        parcel_info=site.parcel_info,
        project_type=site.project_type,
        location=site.location,
        start_date=site.start_date,
        manager_name=site.manager_name,
        bank_name=site.bank_name,
        bank_branch=site.bank_branch,
        account_no=site.account_no,
        iban=site.iban,
        account_title=site.account_title,
        status=site.status,
        notes=site.notes,
        created_at=site.created_at,
        updated_at=site.updated_at,
        summary=compute_site_summary(db, site.id) if include_summary else None,
    )


@router.get("", response_model=List[SiteOut])
def list_sites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sites = db.query(Site).order_by(Site.id.asc()).all()
    return [serialize_site(db, s, include_summary=True) for s in sites]


@router.post("", response_model=SiteOut, status_code=status.HTTP_201_CREATED)
def create_site(
    payload: SiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("editApartments")),
):
    name = payload.name.strip()
    existing = db.query(Site).filter(Site.name == name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu isimde bir şantiye zaten mevcut.",
        )

    site = Site(
        name=name,
        display_label=(payload.display_label or name).strip(),
        parcel_info=payload.parcel_info.strip() if payload.parcel_info else None,
        project_type=payload.project_type.strip() or "Kentsel Dönüşüm & Kat Karşılığı",
        location=payload.location.strip() if payload.location else None,
        start_date=payload.start_date,
        manager_name=payload.manager_name.strip() if payload.manager_name else None,
        bank_name=payload.bank_name.strip() or "Garanti BBVA",
        bank_branch=payload.bank_branch.strip() if payload.bank_branch else None,
        account_no=payload.account_no.strip() if payload.account_no else None,
        iban=payload.iban.strip() if payload.iban else None,
        account_title=payload.account_title.strip() or "Şantiye Hesabı",
        status=payload.status.strip() or "Aktif",
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(site)
    db.flush()

    record_audit(
        db=db,
        user=current_user,
        site_id=site.id,
        action="site.create",
        entity_type="site",
        entity_id=site.id,
        summary=f"Yeni şantiye oluşturuldu: {site.name}",
        details={"location": site.location, "manager_name": site.manager_name},
    )
    db.commit()
    db.refresh(site)
    return serialize_site(db, site, include_summary=True)


@router.get("/{site_id}", response_model=SiteOut)
def get_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")
    return serialize_site(db, site, include_summary=True)


@router.patch("/{site_id}", response_model=SiteOut)
def update_site(
    site_id: int,
    payload: SiteUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("editApartments")),
):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")

    update_data = payload.model_dump(exclude_unset=True)
    if "name" in update_data and update_data["name"]:
        new_name = update_data["name"].strip()
        dup = db.query(Site).filter(Site.name == new_name, Site.id != site.id).first()
        if dup:
            raise HTTPException(status_code=409, detail="Bu isimde başka bir şantiye mevcut.")
        update_data["name"] = new_name

    for field, val in update_data.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(site, field, val)

    record_audit(
        db=db,
        user=current_user,
        site_id=site.id,
        action="site.update",
        entity_type="site",
        entity_id=site.id,
        summary=f"Şantiye bilgileri güncellendi: {site.name}",
        details={"updated_fields": list(update_data.keys())},
    )
    db.commit()
    db.refresh(site)
    return serialize_site(db, site, include_summary=True)


@router.delete("/{site_id}")
def delete_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("editApartments")),
):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")

    site_name = site.name
    # Remove archived PDF files on disk before cascade delete
    statements = db.query(BankStatement).filter(BankStatement.site_id == site.id).all()
    for st in statements:
        try:
            p = Path(st.stored_path)
            if p.exists():
                p.unlink()
        except OSError:
            pass

    record_audit(
        db=db,
        user=current_user,
        site_id=None,
        action="site.delete",
        entity_type="site",
        entity_id=site_id,
        summary=f"Şantiye ve bağlı tüm kayıtlar silindi: {site_name}",
    )
    db.delete(site)
    db.commit()
    return {"ok": True, "message": f"'{site_name}' şantiyesi silindi."}
