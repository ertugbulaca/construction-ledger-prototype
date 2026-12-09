from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ---------- Auth & User Schemas ----------

class PermissionsModel(BaseModel):
    viewPrices: bool = True
    addExpense: bool = True
    viewBankBalance: bool = True
    manageUsers: bool = False
    editApartments: bool = False


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=200)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=200)


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    status: str
    is_root_admin: bool
    last_login_at: Optional[datetime] = None
    permissions: PermissionsModel


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    email: str = Field(..., min_length=4, max_length=255)
    password: str = Field(..., min_length=6, max_length=200)
    role: str = Field(default="Muhasebe & Finans", max_length=120)
    permissions: PermissionsModel = Field(default_factory=PermissionsModel)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    role: Optional[str] = Field(default=None, max_length=120)
    status: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None, min_length=6, max_length=200)
    permissions: Optional[PermissionsModel] = None


# ---------- Site (Şantiye) Schemas ----------

class SiteCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    display_label: Optional[str] = Field(default=None, max_length=255)
    parcel_info: Optional[str] = Field(default=None, max_length=120)
    project_type: str = Field(default="Kentsel Dönüşüm & Kat Karşılığı", max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)
    start_date: Optional[date] = None
    manager_name: Optional[str] = Field(default=None, max_length=150)
    bank_name: str = Field(default="Garanti BBVA", max_length=120)
    bank_branch: Optional[str] = Field(default=None, max_length=150)
    account_no: Optional[str] = Field(default=None, max_length=80)
    iban: Optional[str] = Field(default=None, max_length=80)
    account_title: str = Field(default="Adi Ortaklık Ana Hesabı", max_length=255)
    status: str = Field(default="Aktif", max_length=50)
    notes: Optional[str] = None


class SiteUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    display_label: Optional[str] = Field(default=None, max_length=255)
    parcel_info: Optional[str] = Field(default=None, max_length=120)
    project_type: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)
    start_date: Optional[date] = None
    manager_name: Optional[str] = Field(default=None, max_length=150)
    bank_name: Optional[str] = Field(default=None, max_length=120)
    bank_branch: Optional[str] = Field(default=None, max_length=150)
    account_no: Optional[str] = Field(default=None, max_length=80)
    iban: Optional[str] = Field(default=None, max_length=80)
    account_title: Optional[str] = Field(default=None, max_length=255)
    status: Optional[str] = Field(default=None, max_length=50)
    notes: Optional[str] = None


class MonthlyCashflowPoint(BaseModel):
    month_key: str
    month_label: str
    total_in: float
    total_out: float
    net: float


class SiteFinancialSummary(BaseModel):
    total_in: float
    total_out: float
    net_balance: float
    in_count: int
    out_count: int
    total_transactions: int
    active_contracts: int
    total_apartments: int
    monthly_cashflow: List[MonthlyCashflowPoint]


class SiteOut(BaseModel):
    id: int
    name: str
    display_label: Optional[str] = None
    parcel_info: Optional[str] = None
    project_type: str
    location: Optional[str] = None
    start_date: Optional[date] = None
    manager_name: Optional[str] = None
    bank_name: str
    bank_branch: Optional[str] = None
    account_no: Optional[str] = None
    iban: Optional[str] = None
    account_title: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    summary: Optional[SiteFinancialSummary] = None


# ---------- Apartment Schemas ----------

class ApartmentCreate(BaseModel):
    floor: str = Field(..., min_length=1, max_length=60)
    no: int = Field(..., ge=1, le=9999)
    unit_type: str = Field(default="2+1", max_length=120)
    facade: str = Field(default="Ön Cephe", max_length=120)
    status: str = Field(default="Satılık", max_length=50)
    customer_name: str = Field(default="-", max_length=255)
    phone: Optional[str] = Field(default=None, max_length=60)
    total_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    paid_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    contract_note: str = Field(default="")


class ApartmentUpdate(BaseModel):
    floor: Optional[str] = Field(default=None, min_length=1, max_length=60)
    no: Optional[int] = Field(default=None, ge=1, le=9999)
    unit_type: Optional[str] = Field(default=None, max_length=120)
    facade: Optional[str] = Field(default=None, max_length=120)
    status: Optional[str] = Field(default=None, max_length=50)
    customer_name: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=60)
    total_price: Optional[Decimal] = Field(default=None, ge=0)
    contract_note: Optional[str] = None
    payment_amount: Optional[Decimal] = Field(default=None, gt=0)
    payment_note: Optional[str] = None
    payment_date: Optional[date] = None


class ApartmentOut(BaseModel):
    id: int
    site_id: int
    floor: str
    no: int
    unit_type: str
    facade: str
    status: str
    customer_name: str
    phone: Optional[str] = None
    total_price: float
    paid_amount: float
    contract_note: str
    created_at: datetime
    updated_at: datetime


# ---------- Transaction Schemas ----------

class TransactionCreate(BaseModel):
    tx_date: str = Field(..., description="YYYY-MM-DD veya GG.AA.YYYY")
    direction: str = Field(..., pattern="^(in|out)$")
    amount: Decimal = Field(..., gt=0)
    counterparty: str = Field(..., min_length=1, max_length=255)
    category: str = Field(default="Para Transferi", max_length=120)
    description: str = Field(default="")
    apartment_no: Optional[int] = Field(default=None, ge=1, le=9999)


class TransactionUpdate(BaseModel):
    tx_date: Optional[str] = None
    direction: Optional[str] = Field(default=None, pattern="^(in|out)$")
    amount: Optional[Decimal] = Field(default=None, gt=0)
    counterparty: Optional[str] = Field(default=None, min_length=1, max_length=255)
    category: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    apartment_no: Optional[int] = None


class TransactionOut(BaseModel):
    id: int
    site_id: int
    apartment_id: Optional[int] = None
    apartment_no: Optional[int] = None
    statement_id: Optional[int] = None
    tx_date: date
    date_display: str
    direction: str
    amount: float
    counterparty: str
    category: str
    description: str
    source: str
    created_at: datetime


# ---------- Bank Statement PDF Import Schemas ----------

class PreviewRowOut(BaseModel):
    row_index: int
    tx_date: date
    date_display: str
    counterparty: str
    description: str
    raw_description: str
    category: str
    direction: str
    amount: float
    balance_after: Optional[float] = None
    apartment_no: Optional[int] = None
    dedup_hash: str
    is_duplicate: bool
    duplicate_reason: Optional[str] = None


class StatementPreviewResponse(BaseModel):
    statement_id: int
    original_filename: str
    file_size: int
    detected_bank: Optional[str] = None
    account_holder: Optional[str] = None
    iban: Optional[str] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    parsed_count: int
    duplicate_count: int
    new_count: int
    total_in_preview: float
    total_out_preview: float
    rows: List[PreviewRowOut]


class CommitRowInput(BaseModel):
    row_index: int
    tx_date: str
    counterparty: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    raw_description: str = Field(..., min_length=1)
    category: str = Field(default="Para Transferi", max_length=120)
    direction: str = Field(..., pattern="^(in|out)$")
    amount: Decimal = Field(..., gt=0)
    apartment_no: Optional[int] = None
    dedup_hash: Optional[str] = None


class StatementCommitRequest(BaseModel):
    rows: List[CommitRowInput]


class StatementCommitResponse(BaseModel):
    statement_id: int
    imported_count: int
    skipped_duplicates: int
    total_in_imported: float
    total_out_imported: float
    message: str


class StatementOut(BaseModel):
    id: int
    site_id: int
    original_filename: str
    file_size: int
    account_holder: Optional[str] = None
    iban: Optional[str] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    parsed_count: int
    imported_count: int
    duplicate_count: int
    status: str
    uploaded_by_name: Optional[str] = None
    created_at: datetime


# ---------- Customer & Audit Log Schemas ----------

class CustomerOut(BaseModel):
    name: str
    apartment_no: Optional[int] = None
    floor: str
    site_name: str
    status: str
    total_paid: float
    contract_total: float
    note: str
    phone: str


class AuditLogOut(BaseModel):
    id: int
    site_id: Optional[int] = None
    user_name: str
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    summary: str
    details: Optional[Dict] = None
    created_at: datetime
