from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import Apartment, Site, Transaction
from app.schemas import CustomerOut, MonthlyCashflowPoint, SiteFinancialSummary


TURKISH_MONTHS = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}


def compute_site_summary(db: Session, site_id: int) -> SiteFinancialSummary:
    txs: List[Transaction] = (
        db.query(Transaction)
        .filter(Transaction.site_id == site_id)
        .order_by(Transaction.tx_date.asc(), Transaction.id.asc())
        .all()
    )
    apts: List[Apartment] = db.query(Apartment).filter(Apartment.site_id == site_id).all()

    total_in = Decimal("0.00")
    total_out = Decimal("0.00")
    in_count = 0
    out_count = 0

    monthly: Dict[str, Dict[str, Decimal]] = defaultdict(
        lambda: {"in": Decimal("0.00"), "out": Decimal("0.00")}
    )

    for tx in txs:
        amt = Decimal(tx.amount)
        ym = tx.tx_date.strftime("%Y-%m")
        if tx.direction == "in":
            total_in += amt
            in_count += 1
            monthly[ym]["in"] += amt
        else:
            total_out += amt
            out_count += 1
            monthly[ym]["out"] += amt

    monthly_points: List[MonthlyCashflowPoint] = []
    for ym in sorted(monthly.keys()):
        year_s, month_s = ym.split("-")
        month_name = TURKISH_MONTHS.get(int(month_s), month_s)
        m_in = monthly[ym]["in"]
        m_out = monthly[ym]["out"]
        monthly_points.append(
            MonthlyCashflowPoint(
                month_key=ym,
                month_label=f"{month_name} {year_s}",
                total_in=float(m_in),
                total_out=float(m_out),
                net=float(m_in - m_out),
            )
        )

    active_contracts = sum(1 for a in apts if a.status != "Satılık")

    return SiteFinancialSummary(
        total_in=float(total_in),
        total_out=float(total_out),
        net_balance=float(total_in - total_out),
        in_count=in_count,
        out_count=out_count,
        total_transactions=len(txs),
        active_contracts=active_contracts,
        total_apartments=len(apts),
        monthly_cashflow=monthly_points,
    )


def build_site_customers(db: Session, site: Site, search: str = "") -> List[CustomerOut]:
    apts: List[Apartment] = (
        db.query(Apartment)
        .filter(Apartment.site_id == site.id)
        .order_by(Apartment.no.desc())
        .all()
    )
    txs: List[Transaction] = (
        db.query(Transaction)
        .filter(Transaction.site_id == site.id, Transaction.direction == "in")
        .order_by(Transaction.tx_date.desc(), Transaction.id.desc())
        .all()
    )

    apt_by_no = {a.no: a for a in apts}
    customers_map: Dict[str, CustomerOut] = {}

    for a in apts:
        if a.customer_name and a.customer_name != "-" and "Kat Karşılığı" not in a.customer_name:
            customers_map[a.customer_name] = CustomerOut(
                name=a.customer_name,
                apartment_no=a.no,
                floor=a.floor,
                site_name=site.name,
                status=a.status,
                total_paid=float(a.paid_amount),
                contract_total=float(a.total_price),
                note=a.contract_note or "Sözleşme kaydı",
                phone=a.phone or "0 (532) *** ** **",
            )

    for tx in txs:
        cname = (tx.counterparty or "").strip()
        if not cname or cname in ("Ortaklık Hesabı", "Şirket İçi Transfer", "Kasa / Şantiye"):
            continue
        if cname.upper().startswith("ÖRNEK İNŞAAT"):
            continue

        if cname not in customers_map:
            linked_apt = apt_by_no.get(tx.apartment_no) if tx.apartment_no else None
            customers_map[cname] = CustomerOut(
                name=cname,
                apartment_no=tx.apartment_no,
                floor=linked_apt.floor if linked_apt else "-",
                site_name=site.name,
                status=linked_apt.status if linked_apt else "Peşinat Alındı",
                total_paid=float(tx.amount),
                contract_total=float(linked_apt.total_price) if linked_apt else float(tx.amount * 5),
                note=(tx.description[:85] + "...") if len(tx.description) > 85 else tx.description,
                phone=(linked_apt.phone if linked_apt and linked_apt.phone else "0 (535) *** ** **"),
            )

    result = list(customers_map.values())
    if search.strip():
        q = search.strip().lower()
        result = [
            c
            for c in result
            if q in c.name.lower() or (c.apartment_no is not None and q in str(c.apartment_no))
        ]
    return result
