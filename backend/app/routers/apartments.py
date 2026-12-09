from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Apartment, Site, Transaction, User
from app.schemas import ApartmentCreate, ApartmentOut, ApartmentUpdate
from app.security import get_current_user, require_permission
from app.services.audit import record_audit


router = APIRouter(prefix="/api/sites/{site_id}/apartments", tags=["Apartments"])


def _get_site_or_404(db: Session, site_id: int) -> Site:
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")
    return site


def serialize_apartment(a: Apartment) -> ApartmentOut:
    return ApartmentOut(
        id=a.id,
        site_id=a.site_id,
        floor=a.floor,
        no=a.no,
        unit_type=a.unit_type,
        facade=a.facade,
        status=a.status,
        customer_name=a.customer_name,
        phone=a.phone,
        total_price=float(a.total_price),
        paid_amount=float(a.paid_amount),
        contract_note=a.contract_note,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


@router.get("", response_model=List[ApartmentOut])
def list_apartments(
    site_id: int,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_site_or_404(db, site_id)
    q = db.query(Apartment).filter(Apartment.site_id == site_id)
    if status_filter and status_filter != "Tümü":
        q = q.filter(Apartment.status == status_filter)
    apts = q.order_by(Apartment.no.desc()).all()
    return [serialize_apartment(a) for a in apts]


@router.post("", response_model=ApartmentOut, status_code=status.HTTP_201_CREATED)
def create_apartment(
    site_id: int,
    payload: ApartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("editApartments")),
):
    site = _get_site_or_404(db, site_id)
    dup = (
        db.query(Apartment)
        .filter(Apartment.site_id == site_id, Apartment.no == payload.no)
        .first()
    )
    if dup:
        raise HTTPException(
            status_code=409,
            detail=f"Bu şantiyede Daire {payload.no} zaten kayıtlı.",
        )

    apt = Apartment(
        site_id=site_id,
        floor=payload.floor.strip(),
        no=payload.no,
        unit_type=payload.unit_type.strip() or "2+1",
        facade=payload.facade.strip() or "Ön Cephe",
        status=payload.status.strip() or "Satılık",
        customer_name=payload.customer_name.strip() or "-",
        phone=payload.phone.strip() if payload.phone else None,
        total_price=Decimal(payload.total_price).quantize(Decimal("0.01")),
        paid_amount=Decimal(payload.paid_amount).quantize(Decimal("0.01")),
        contract_note=payload.contract_note.strip() or "Yeni eklenen bağımsız bölüm",
    )
    db.add(apt)
    db.flush()

    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="apartment.create",
        entity_type="apartment",
        entity_id=apt.id,
        summary=f"{site.name} - Daire {apt.no} ({apt.floor}) eklendi.",
        details={"no": apt.no, "floor": apt.floor, "status": apt.status},
    )
    db.commit()
    db.refresh(apt)
    return serialize_apartment(apt)


@router.patch("/{apt_id}", response_model=ApartmentOut)
def update_apartment(
    site_id: int,
    apt_id: int,
    payload: ApartmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    site = _get_site_or_404(db, site_id)
    apt = (
        db.query(Apartment)
        .filter(Apartment.id == apt_id, Apartment.site_id == site_id)
        .first()
    )
    if not apt:
        raise HTTPException(status_code=404, detail="Daire bulunamadı.")

    perms = current_user.permissions
    has_payment = payload.payment_amount is not None and payload.payment_amount > 0
    if not current_user.is_root_admin:
        if has_payment and not perms.get("addExpense", False):
            raise HTTPException(status_code=403, detail="Tahsilat ekleme yetkiniz yok.")
        if not perms.get("editApartments", False) and not has_payment:
            raise HTTPException(status_code=403, detail="Daire düzenleme yetkiniz yok.")

    update_data = payload.model_dump(
        exclude_unset=True, exclude={"payment_amount", "payment_note", "payment_date"}
    )
    if "no" in update_data and update_data["no"] != apt.no:
        dup = (
            db.query(Apartment)
            .filter(Apartment.site_id == site_id, Apartment.no == update_data["no"], Apartment.id != apt.id)
            .first()
        )
        if dup:
            raise HTTPException(status_code=409, detail=f"Daire {update_data['no']} zaten mevcut.")

    for field, val in update_data.items():
        if field == "customer_name":
            val = (val or "").strip() or "-"
        elif isinstance(val, str):
            val = val.strip()
        elif field == "total_price" and val is not None:
            val = Decimal(val).quantize(Decimal("0.01"))
        setattr(apt, field, val)

    summary_parts = [f"Daire {apt.no} bilgileri güncellendi"]
    if has_payment and payload.payment_amount is not None:
        added = Decimal(payload.payment_amount).quantize(Decimal("0.01"))
        apt.paid_amount = (Decimal(apt.paid_amount) + added).quantize(Decimal("0.01"))
        pay_date = payload.payment_date or date.today()
        cust_label = apt.customer_name if apt.customer_name != "-" else "Müşteri Tahsilatı"
        note = (payload.payment_note or "").strip() or "Ara Ödeme / Taksit"
        desc = f"{cust_label.upper()} - {site.name} Daire {apt.no} ({note})"

        tx = Transaction(
            site_id=site_id,
            apartment_id=apt.id,
            apartment_no=apt.no,
            tx_date=pay_date,
            direction="in",
            amount=added,
            counterparty=cust_label,
            category="Para Transferi",
            description=desc,
            raw_description=desc,
            source="apartment_payment",
            dedup_hash=None,
            created_by_id=current_user.id,
        )
        db.add(tx)
        summary_parts.append(f"{added:.2f} TL tahsilat işlendi")

    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="apartment.update",
        entity_type="apartment",
        entity_id=apt.id,
        summary=" • ".join(summary_parts),
        details={"no": apt.no, "status": apt.status, "customer": apt.customer_name},
    )
    db.commit()
    db.refresh(apt)
    return serialize_apartment(apt)


@router.delete("/{apt_id}")
def delete_apartment(
    site_id: int,
    apt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("editApartments")),
):
    site = _get_site_or_404(db, site_id)
    apt = (
        db.query(Apartment)
        .filter(Apartment.id == apt_id, Apartment.site_id == site_id)
        .first()
    )
    if not apt:
        raise HTTPException(status_code=404, detail="Daire bulunamadı.")

    apt_no = apt.no
    apt_floor = apt.floor
    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="apartment.delete",
        entity_type="apartment",
        entity_id=apt_id,
        summary=f"{site.name} - Daire {apt_no} ({apt_floor}) silindi.",
    )
    db.delete(apt)
    db.commit()
    return {"ok": True, "message": f"Daire {apt_no} silindi."}
