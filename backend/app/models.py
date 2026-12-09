from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import json
from typing import Dict, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


DEFAULT_PERMISSIONS: Dict[str, bool] = {
    "viewPrices": True,
    "addExpense": True,
    "viewBankBalance": True,
    "manageUsers": False,
    "editApartments": False,
}

ADMIN_PERMISSIONS: Dict[str, bool] = {
    "viewPrices": True,
    "addExpense": True,
    "viewBankBalance": True,
    "manageUsers": True,
    "editApartments": True,
}


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(120), nullable=False, default="Muhasebe & Finans")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="Aktif")
    is_root_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    permissions_json: Mapped[str] = mapped_column(
        Text, nullable=False, default=lambda: json.dumps(DEFAULT_PERMISSIONS)
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    @property
    def permissions(self) -> Dict[str, bool]:
        try:
            parsed = json.loads(self.permissions_json or "{}")
        except json.JSONDecodeError:
            parsed = {}
        merged = dict(DEFAULT_PERMISSIONS)
        for k in merged:
            if k in parsed:
                merged[k] = bool(parsed[k])
        if self.is_root_admin:
            return dict(ADMIN_PERMISSIONS)
        return merged

    @permissions.setter
    def permissions(self, value: Dict[str, bool]) -> None:
        merged = dict(DEFAULT_PERMISSIONS)
        for k in merged:
            if k in value:
                merged[k] = bool(value[k])
        self.permissions_json = json.dumps(merged)


class Site(Base):
    __tablename__ = "sites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    display_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    parcel_info: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    project_type: Mapped[str] = mapped_column(
        String(150), nullable=False, default="Kentsel Dönüşüm & Kat Karşılığı"
    )
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    manager_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    bank_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Garanti BBVA")
    bank_branch: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    account_no: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    iban: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    account_title: Mapped[str] = mapped_column(
        String(255), nullable=False, default="Adi Ortaklık Ana Hesabı"
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Aktif")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    apartments = relationship("Apartment", back_populates="site", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="site", cascade="all, delete-orphan")
    statements = relationship("BankStatement", back_populates="site", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="site", cascade="all, delete-orphan")


class Apartment(Base):
    __tablename__ = "apartments"
    __table_args__ = (UniqueConstraint("site_id", "no", name="uq_apartment_site_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    site_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    floor: Mapped[str] = mapped_column(String(60), nullable=False)
    no: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_type: Mapped[str] = mapped_column(String(120), nullable=False, default="2+1")
    facade: Mapped[str] = mapped_column(String(120), nullable=False, default="Ön Cephe")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Satılık")
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False, default="-")
    phone: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    total_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    contract_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    site = relationship("Site", back_populates="apartments")
    transactions = relationship("Transaction", back_populates="apartment")


class BankStatement(Base):
    __tablename__ = "bank_statements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    site_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    account_holder: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    iban: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    period_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    period_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    parsed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    imported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="preview")
    preview_rows_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_by_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_by_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    site = relationship("Site", back_populates="statements")
    transactions = relationship("Transaction", back_populates="statement")


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (UniqueConstraint("site_id", "dedup_hash", name="uq_tx_site_dedup"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    site_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    apartment_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("apartments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    apartment_no: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    statement_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("bank_statements.id", ondelete="SET NULL"), nullable=True, index=True
    )
    tx_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # 'in' | 'out'
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    counterparty: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False, default="Para Transferi")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    raw_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    dedup_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    created_by_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    site = relationship("Site", back_populates="transactions")
    apartment = relationship("Apartment", back_populates="transactions")
    statement = relationship("BankStatement", back_populates="transactions")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    site_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=True, index=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    user_name: Mapped[str] = mapped_column(String(200), nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    site = relationship("Site", back_populates="audit_logs")
