from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Apartment, BankStatement, Site, Transaction, User
from app.schemas import (
    PreviewRowOut,
    StatementCommitRequest,
    StatementCommitResponse,
    StatementOut,
    StatementPreviewResponse,
)
from app.security import get_current_user, require_permission
from app.services.audit import record_audit
from app.services.pdf_parser import (
    compute_dedup_hash,
    format_turkish_date,
    normalize_for_dedup,
    parse_garanti_pdf,
    parse_turkish_date,
)


router = APIRouter(prefix="/api/sites/{site_id}/statements", tags=["Bank Statements"])

MAX_PDF_BYTES = 25 * 1024 * 1024  # 25 MB


def _get_site_or_404(db: Session, site_id: int) -> Site:
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Şantiye bulunamadı.")
    return site


def serialize_statement(st: BankStatement) -> StatementOut:
    return StatementOut(
        id=st.id,
        site_id=st.site_id,
        original_filename=st.original_filename,
        file_size=st.file_size,
        account_holder=st.account_holder,
        iban=st.iban,
        period_start=st.period_start,
        period_end=st.period_end,
        parsed_count=st.parsed_count,
        imported_count=st.imported_count,
        duplicate_count=st.duplicate_count,
        status=st.status,
        uploaded_by_name=st.uploaded_by_name,
        created_at=st.created_at,
    )


def _existing_dedup_sets(db: Session, site_id: int) -> Tuple[Set[str], Set[Tuple[str, str, int, str]]]:
    rows = (
        db.query(
            Transaction.dedup_hash,
            Transaction.tx_date,
            Transaction.direction,
            Transaction.amount,
            Transaction.raw_description,
            Transaction.description,
        )
        .filter(Transaction.site_id == site_id)
        .all()
    )
    hashes: Set[str] = set()
    signatures: Set[Tuple[str, str, int, str]] = set()
    for d_hash, tx_d, direc, amt, raw_d, disp_d in rows:
        if d_hash:
            hashes.add(d_hash)
        amt_cents = int((Decimal(amt).quantize(Decimal("0.01"))) * 100)
        signatures.add((tx_d.isoformat(), direc, amt_cents, normalize_for_dedup(raw_d or disp_d or "")))
        if disp_d and disp_d != raw_d:
            signatures.add((tx_d.isoformat(), direc, amt_cents, normalize_for_dedup(disp_d)))
    return hashes, signatures


@router.get("", response_model=List[StatementOut])
def list_statements(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("viewBankBalance")),
):
    _get_site_or_404(db, site_id)
    items = (
        db.query(BankStatement)
        .filter(BankStatement.site_id == site_id, BankStatement.status == "committed")
        .order_by(BankStatement.created_at.desc(), BankStatement.id.desc())
        .all()
    )
    return [serialize_statement(st) for st in items]


@router.post("/preview", response_model=StatementPreviewResponse)
async def preview_statement_pdf(
    site_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    _get_site_or_404(db, site_id)
    filename = (file.filename or "ekstre.pdf").strip()
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lütfen yalnızca PDF formatında banka ekstresi yükleyin.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Yüklenen PDF dosyası boş.")
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=400, detail="PDF dosya boyutu 25 MB sınırını aşıyor.")
    if not content[:5].startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Geçerli bir PDF dosyası değil.")

    file_sha = hashlib.sha256(content).hexdigest()
    site_dir = settings.upload_path / f"site_{site_id}"
    site_dir.mkdir(parents=True, exist_ok=True)
    stored_file = site_dir / f"{uuid.uuid4().hex}.pdf"
    stored_file.write_bytes(content)

    try:
        parsed = parse_garanti_pdf(str(stored_file))
    except Exception as exc:
        try:
            stored_file.unlink()
        except OSError:
            pass
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"PDF ayrıştırılamadı: {exc}",
        )

    existing_hashes, existing_sigs = _existing_dedup_sets(db, site_id)

    preview_rows: List[PreviewRowOut] = []
    dup_count = 0
    total_in = Decimal("0.00")
    total_out = Decimal("0.00")

    for r in parsed.rows:
        amt_cents = int((r.amount.quantize(Decimal("0.01"))) * 100)
        sig = (r.tx_date.isoformat(), r.direction, amt_cents, normalize_for_dedup(r.raw_description))
        is_dup = (r.dedup_hash in existing_hashes) or (sig in existing_sigs)
        if is_dup:
            dup_count += 1
        if r.direction == "in":
            total_in += r.amount
        else:
            total_out += r.amount

        preview_rows.append(
            PreviewRowOut(
                row_index=r.row_index,
                tx_date=r.tx_date,
                date_display=format_turkish_date(r.tx_date),
                counterparty=r.counterparty,
                description=r.description,
                raw_description=r.raw_description,
                category=r.category,
                direction=r.direction,
                amount=float(r.amount),
                balance_after=float(r.balance_after) if r.balance_after is not None else None,
                apartment_no=r.apartment_no,
                dedup_hash=r.dedup_hash,
                is_duplicate=is_dup,
                duplicate_reason=(
                    "Aynı tarih, tutar ve açıklama ile bu şantiyede zaten kayıtlı (mükerrer)"
                    if is_dup
                    else None
                ),
            )
        )

    st = BankStatement(
        site_id=site_id,
        original_filename=filename,
        stored_path=str(stored_file),
        file_size=len(content),
        file_sha256=file_sha,
        account_holder=parsed.account_holder,
        iban=parsed.iban,
        period_start=parsed.period_start,
        period_end=parsed.period_end,
        parsed_count=len(preview_rows),
        imported_count=0,
        duplicate_count=dup_count,
        status="preview",
        preview_rows_json=json.dumps([r.model_dump(mode="json") for r in preview_rows], ensure_ascii=False),
        uploaded_by_id=current_user.id,
        uploaded_by_name=current_user.name,
    )
    db.add(st)
    db.commit()
    db.refresh(st)

    return StatementPreviewResponse(
        statement_id=st.id,
        original_filename=st.original_filename,
        file_size=st.file_size,
        detected_bank=parsed.detected_bank,
        account_holder=st.account_holder,
        iban=st.iban,
        period_start=st.period_start,
        period_end=st.period_end,
        parsed_count=len(preview_rows),
        duplicate_count=dup_count,
        new_count=len(preview_rows) - dup_count,
        total_in_preview=float(total_in),
        total_out_preview=float(total_out),
        rows=preview_rows,
    )


@router.post("/{statement_id}/commit", response_model=StatementCommitResponse)
def commit_statement_rows(
    site_id: int,
    statement_id: int,
    payload: StatementCommitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    site = _get_site_or_404(db, site_id)
    st = (
        db.query(BankStatement)
        .filter(BankStatement.id == statement_id, BankStatement.site_id == site_id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Önizleme kaydı bulunamadı.")
    if st.status == "committed":
        raise HTTPException(status_code=409, detail="Bu PDF ekstresi zaten bilançoya aktarılmış.")

    existing_hashes, existing_sigs = _existing_dedup_sets(db, site_id)
    batch_occ: Dict[Tuple[str, str, int, str], int] = defaultdict(int)
    apt_by_no = {
        a.no: a for a in db.query(Apartment).filter(Apartment.site_id == site_id).all()
    }

    imported = 0
    skipped = 0
    total_in = Decimal("0.00")
    total_out = Decimal("0.00")

    for row in payload.rows:
        try:
            tx_date = parse_turkish_date(row.tx_date)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        amount = Decimal(row.amount).quantize(Decimal("0.01"))
        amt_cents = int(amount * 100)
        raw_desc = (row.raw_description or row.description).strip()
        sig = (tx_date.isoformat(), row.direction, amt_cents, normalize_for_dedup(raw_desc))
        batch_occ[sig] += 1
        d_hash = row.dedup_hash or compute_dedup_hash(
            tx_date=tx_date,
            direction=row.direction,
            amount=amount,
            raw_description=raw_desc,
            occurrence=batch_occ[sig],
        )

        # Strictly block double-writing duplicates into the balance sheet
        if d_hash in existing_hashes or (batch_occ[sig] == 1 and sig in existing_sigs):
            skipped += 1
            continue

        existing_hashes.add(d_hash)
        existing_sigs.add(sig)

        linked_apt: Optional[Apartment] = None
        if row.apartment_no is not None:
            linked_apt = apt_by_no.get(row.apartment_no)
            if linked_apt and row.direction == "in":
                linked_apt.paid_amount = (Decimal(linked_apt.paid_amount) + amount).quantize(Decimal("0.01"))
                if linked_apt.customer_name == "-" and row.counterparty.strip():
                    linked_apt.customer_name = row.counterparty.strip()
                if linked_apt.status == "Satılık":
                    linked_apt.status = "Peşinat Alındı"

        tx = Transaction(
            site_id=site_id,
            apartment_id=linked_apt.id if linked_apt else None,
            apartment_no=row.apartment_no,
            statement_id=st.id,
            tx_date=tx_date,
            direction=row.direction,
            amount=amount,
            counterparty=row.counterparty.strip(),
            category=(row.category or "Para Transferi").strip(),
            description=row.description.strip(),
            raw_description=raw_desc,
            source="pdf_import",
            dedup_hash=d_hash,
            created_by_id=current_user.id,
        )
        db.add(tx)
        imported += 1
        if row.direction == "in":
            total_in += amount
        else:
            total_out += amount

    st.status = "committed"
    st.imported_count = imported
    st.duplicate_count = max(st.duplicate_count, skipped)
    st.preview_rows_json = None

    # Update site IBAN/account metadata if site did not have one yet
    if st.iban and not site.iban:
        site.iban = st.iban

    record_audit(
        db=db,
        user=current_user,
        site_id=site_id,
        action="statement.import",
        entity_type="bank_statement",
        entity_id=st.id,
        summary=(
            f"PDF ekstresi aktarıldı: {st.original_filename} "
            f"({imported} yeni kayıt eklendi, {skipped} mükerrer atlandı)"
        ),
        details={
            "filename": st.original_filename,
            "imported_count": imported,
            "skipped_duplicates": skipped,
            "total_in": float(total_in),
            "total_out": float(total_out),
        },
    )
    db.commit()

    return StatementCommitResponse(
        statement_id=st.id,
        imported_count=imported,
        skipped_duplicates=skipped,
        total_in_imported=float(total_in),
        total_out_imported=float(total_out),
        message=(
            f"{imported} kayıt bilançoya eklendi."
            + (f" {skipped} mükerrer kayıt engellendi." if skipped > 0 else "")
        ),
    )


@router.get("/{statement_id}/download")
def download_statement_pdf(
    site_id: int,
    statement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("viewBankBalance")),
):
    _get_site_or_404(db, site_id)
    st = (
        db.query(BankStatement)
        .filter(BankStatement.id == statement_id, BankStatement.site_id == site_id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Arşivlenmiş PDF bulunamadı.")

    file_path = Path(st.stored_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="PDF dosyası diskte bulunamadı.")

    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=st.original_filename,
    )


@router.delete("/{statement_id}")
def delete_statement(
    site_id: int,
    statement_id: int,
    delete_transactions: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("addExpense")),
):
    _get_site_or_404(db, site_id)
    st = (
        db.query(BankStatement)
        .filter(BankStatement.id == statement_id, BankStatement.site_id == site_id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="PDF kaydı bulunamadı.")

    removed_tx_count = 0
    if delete_transactions:
        linked_txs = (
            db.query(Transaction)
            .filter(Transaction.site_id == site_id, Transaction.statement_id == st.id)
            .all()
        )
        for tx in linked_txs:
            if tx.apartment_id and tx.direction == "in":
                apt = db.query(Apartment).filter(Apartment.id == tx.apartment_id).first()
                if apt:
                    apt.paid_amount = max(
                        Decimal("0.00"),
                        (Decimal(apt.paid_amount) - Decimal(tx.amount)).quantize(Decimal("0.01")),
                    )
            db.delete(tx)
            removed_tx_count += 1

    try:
        p = Path(st.stored_path)
        if p.exists():
            p.unlink()
    except OSError:
        pass

    filename = st.original_filename
    was_committed = st.status == "committed"
    db.delete(st)

    if was_committed:
        record_audit(
            db=db,
            user=current_user,
            site_id=site_id,
            action="statement.delete",
            entity_type="bank_statement",
            entity_id=statement_id,
            summary=(
                f"Arşiv PDF silindi: {filename}"
                + (f" ({removed_tx_count} bağlı işlem de geri alındı)" if removed_tx_count else "")
            ),
        )
    db.commit()
    return {
        "ok": True,
        "deleted_transactions": removed_tx_count,
        "message": f"'{filename}' silindi.",
    }
