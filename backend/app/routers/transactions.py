from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Apartment, Site, Transaction, User
from app.schemas import TransactionCreate, TransactionOut, TransactionUpdate
from app.security import get_current_user, require_permission
from app.services.audit import record_audit
from app.services.pdf_parser import format_turkish_date, parse_turkish_date


router = APIRouter(prefix="/api/sites/{site_id}/transactions", tags=["Transactions"])


def _get_site_or_404(db: Session, site_id: int) -> Site:
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")
    return site


def serialize_transaction(tx: Transaction) -> TransactionOut:
    return TransactionOut(
        id=tx.id,
        site_id=tx.site_id,
        apartment_id=tx.apartment_id,
        apartment_no=tx.apartment_no,
        statement_id=tx.statement_id,
        tx_date=tx.tx_date,
        date_display=format_turkish_date(tx.tx_date),
        direction=tx.direction,
        amount=float(tx.amount),
        counterparty=tx.counterparty,
        category=tx.category,
        description=tx.description,
        source=tx.source,
        created_at=tx.created_at,
    )


@router.get("", response_model=List[TransactionOut])
def list_transactions(
    site_id: int,
    direction: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_site_or_404(db, site_id)
    q = db.query(Transaction).filter(Transaction.site_id == site_id)
    if direction in ("in", "out"):
        q = q.filter(Transaction.direction == direction)
    if category and category != "all":
        q = q.filter(Transaction.category == category)

    txs = q.order_by(Transaction.tx_date.desc(), Transaction.id.desc()).all()

    if search and search.strip():
        needle = search.strip().lower()
        txs = [
            t
            for t in txs
            if needle in t.description.lower()
            or needle in t.counterparty.lower()
            or needle in t.category.lower()
            or (t.apartment_no is not None and needle in str(t.apartment_no))
        ]

    return [serialize_transaction(t) for t in txs]


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    site_id: int,
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    _get_site_or_404(db, site_id)
    try:
        tx_date = parse_turkish_date(payload.tx_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    amount = Decimal(payload.amount).quantize(Decimal("0.01"))
    counterparty = payload.counterparty.strip()
    category = payload.category.strip() or "Para Transferi"
    description = payload.description.strip() or f"{counterparty} - {category}"

    linked_apt: Optional[Apartment] = None
    if payload.apartment_no is not None:
        linked_apt = (
            db.query(Apartment)
            .filter(Apartment.site_id == site_id, Apartment.no == payload.apartment_no)
            .first()
        )
        if linked_apt and payload.direction == "in":
            linked_apt.paid_amount = (Decimal(linked_apt.paid_amount) + amount).quantize(Decimal("0.01"))
            if linked_apt.customer_name == "-" and counterparty:
                linked_apt.customer_name = counterparty
            if linked_apt.status == "Satılık":
                linked_apt.status = "Peşinat Alındı"

    tx = Transaction(
        site_id=site_id,
        apartment_id=linked_apt.id if linked_apt else None,
        apartment_no=payload.apartment_no,
        tx_date=tx_date,
        direction=payload.direction,
        amount=amount,
        counterparty=counterparty,
        category=category,
        description=description,
        raw_description=description,
        source="manual",
        dedup_hash=None,
        created_by_id=current_user.id,
    )
    db.add(tx)
    db.flush()

    sign = "+" if tx.direction == "in" else "-"
    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="transaction.create",
        entity_type="transaction",
        entity_id=tx.id,
        summary=f"Manuel finansal işlem eklendi: {tx.counterparty} ({sign}{amount:.2f} TL)",
        details={"direction": tx.direction, "amount": float(amount), "apartment_no": tx.apartment_no},
    )
    db.commit()
    db.refresh(tx)
    return serialize_transaction(tx)


@router.patch("/{tx_id}", response_model=TransactionOut)
def update_transaction(
    site_id: int,
    tx_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    _get_site_or_404(db, site_id)
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == tx_id, Transaction.site_id == site_id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Finansal işlem bulunamadı.")

    old_direction = tx.direction
    old_amount = Decimal(tx.amount)
    old_apt_id = tx.apartment_id

    data = payload.model_dump(exclude_unset=True)
    if "tx_date" in data and data["tx_date"]:
        try:
            tx.tx_date = parse_turkish_date(data["tx_date"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    if "direction" in data and data["direction"]:
        tx.direction = data["direction"]
    if "amount" in data and data["amount"] is not None:
        tx.amount = Decimal(data["amount"]).quantize(Decimal("0.01"))
    if "counterparty" in data and data["counterparty"] is not None:
        tx.counterparty = data["counterparty"].strip()
    if "category" in data and data["category"] is not None:
        tx.category = data["category"].strip()
    if "description" in data and data["description"] is not None:
        tx.description = data["description"].strip()
    if "apartment_no" in data:
        tx.apartment_no = data["apartment_no"]
        if tx.apartment_no is not None:
            apt = (
                db.query(Apartment)
                .filter(Apartment.site_id == site_id, Apartment.no == tx.apartment_no)
                .first()
            )
            tx.apartment_id = apt.id if apt else None
        else:
            tx.apartment_id = None

    # Reconcile apartment paid_amount if direction, amount, or apartment link changed
    if old_apt_id and old_direction == "in":
        old_apt = db.query(Apartment).filter(Apartment.id == old_apt_id).first()
        if old_apt:
            old_apt.paid_amount = max(
                Decimal("0.00"), (Decimal(old_apt.paid_amount) - old_amount).quantize(Decimal("0.01"))
            )
    if tx.apartment_id and tx.direction == "in":
        new_apt = db.query(Apartment).filter(Apartment.id == tx.apartment_id).first()
        if new_apt:
            new_apt.paid_amount = (Decimal(new_apt.paid_amount) + Decimal(tx.amount)).quantize(Decimal("0.01"))

    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="transaction.update",
        entity_type="transaction",
        entity_id=tx.id,
        summary=f"Finansal işlem güncellendi: {tx.counterparty} ({tx.amount:.2f} TL)",
    )
    db.commit()
    db.refresh(tx)
    return serialize_transaction(tx)


@router.delete("/{tx_id}")
def delete_transaction(
    site_id: int,
    tx_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    _get_site_or_404(db, site_id)
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == tx_id, Transaction.site_id == site_id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Finansal işlem bulunamadı.")

    # Reverse apartment paid_amount if this incoming payment was linked to an apartment
    if tx.apartment_id and tx.direction == "in":
        apt = db.query(Apartment).filter(Apartment.id == tx.apartment_id).first()
        if apt:
            apt.paid_amount = max(
                Decimal("0.00"), (Decimal(apt.paid_amount) - Decimal(tx.amount)).quantize(Decimal("0.01"))
            )

    summary = f"Finansal işlem silindi: {tx.counterparty} ({'+' if tx.direction == 'in' else '-'}{tx.amount:.2f} TL)"
    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="transaction.delete",
        entity_type="transaction",
        entity_id=tx.id,
        summary=summary,
    )
    db.delete(tx)
    db.commit()
    return {"ok": True, "message": "İşlem silindi ve bilanço güncellendi."}
