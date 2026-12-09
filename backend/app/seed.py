from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import json

from sqlalchemy.orm import Session

from app.config import settings
from app.models import ADMIN_PERMISSIONS, Apartment, AuditLog, Site, Transaction, User
from app.security import hash_password
from app.services.pdf_parser import compute_dedup_hash, parse_turkish_date


SEED_APARTMENTS_SITE_A = [
    # 3. Kat
    ("3. Kat", 10, "3+1 Dubleks", "Güney-Batı", "Satılık", "-", 4500000, 0, "Satışa hazır müteahhit payı"),
    ("3. Kat", 9, "3+1 Dubleks", "Güney-Doğu", "Rezerve", "Ahmet Yılmaz", 4500000, 0, "Opsiyonlu rezervasyon"),
    ("3. Kat", 8, "2+1", "Ön Cephe", "Peşinat Alındı", "Ayşe Demir", 3200000, 250000, "3. Kat 8 nolu daire peşinatı alındı"),
    # 2. Kat
    ("2. Kat", 7, "2+1", "Arka Cephe", "Hak Sahibi", "Mehmet Kaya (Kat Karşılığı)", 0, 0, "Kat Karşılığı Hak Sahibi Dairesi"),
    ("2. Kat", 6, "2+1", "Ön Cephe", "Taksitli", "Zeynep Çelik", 2800000, 200000, "1. Taksit ödemesi alındı"),
    ("2. Kat", 5, "2+1", "Yan Cephe", "Peşinat Alındı", "Mustafa Şahin", 2750000, 180000, "Sözleşme peşinat ödemesi"),
    # 1. Kat
    ("1. Kat", 4, "2+1", "Ön Cephe", "Peşinat Alındı", "Elif Yıldız", 2600000, 220000, "Kentsel dönüşüm peşinatı"),
    ("1. Kat", 3, "1+1", "Arka Cephe", "Satılık", "-", 2100000, 0, "Satışa hazır"),
    # Zemin Kat
    ("Zemin Kat", 2, "Ticari Dükkan (100 m²)", "Cadde Cephe", "Satılık", "-", 6000000, 0, "Cadde üzeri köşe dükkan"),
    ("Zemin Kat", 1, "Ticari Dükkan (85 m²)", "Cadde Cephe", "Hak Sahibi", "Arsa Sahibi Ortak Payı", 0, 0, "Kat karşılığı ticari alan"),
]

SEED_APARTMENTS_SITE_B = [
    ("2. Kat", 4, "3+1", "Güney Cephe", "Satılık", "-", 5000000, 0, "Lansman fiyatı"),
    ("2. Kat", 3, "3+1", "Doğu Cephe", "Rezerve", "Ali Öztürk", 4850000, 0, "Kapora bekleniyor"),
    ("1. Kat", 2, "2+1", "Batı Cephe", "Satılık", "-", 3900000, 0, "Satışa hazır"),
    ("1. Kat", 1, "2+1", "Kuzey Cephe", "Hak Sahibi", "Arsa Sahibi Payı", 0, 0, "Kat karşılığı"),
]

# Tuple: (date_str, display_description, raw_pdf_description, category, direction, amount, apt_no, counterparty)
# Anonim örnek hareketler (Toplam Giren: 850.500,00 TL | Toplam Çıkan: 436.250,50 TL | Net: 414.249,50 TL)
SEED_TRANSACTIONS_SITE_A = [
    (
        "04.12.2026",
        "ÖRNEK İNŞAAT A.Ş.--HVL-CEP ŞUBE",
        "ÖRNEK İNŞAAT A.Ş.--HVL-CEP ŞUBE",
        "Para Transferi",
        "out",
        Decimal("35000.00"),
        None,
        "ÖRNEK İNŞAAT A.Ş.",
    ),
    (
        "27.11.2026",
        "AYŞE DEMİR-3. Kat 8 nolu daire peşinat ödemesi-FAST-100000001",
        "AYŞE DEMİR-3. Kat 8 nolu daire peşinat ödemesi-FAST-100000001",
        "Para Transferi",
        "in",
        Decimal("250000.00"),
        8,
        "AYŞE DEMİR",
    ),
    (
        "24.11.2026",
        "PARA ÇEKME",
        "PARA ÇEKME",
        "Para Çekme",
        "out",
        Decimal("400000.00"),
        None,
        "PARA ÇEKME",
    ),
    (
        "20.11.2026",
        "Örnek Sigorta-0000000001-ISYERI Poliçesi Prim Tahsilatı",
        "Örnek Sigorta-0000000001-ISYERI Poliçesi Prim Tahsilatı",
        "Sigorta",
        "out",
        Decimal("1250.50"),
        None,
        "Örnek Sigorta",
    ),
    (
        "17.11.2026",
        "ZEYNEP ÇELİK-DAİRE 6 1. TAKSİT ÖDEMESİ-FAST-100000002",
        "ZEYNEP ÇELİK-DAİRE 6 1. TAKSİT ÖDEMESİ-FAST-100000002",
        "Para Transferi",
        "in",
        Decimal("200000.00"),
        6,
        "ZEYNEP ÇELİK",
    ),
    (
        "10.11.2026",
        "ÖRNEK İNŞAAT A.Ş.--HVL-CEP ŞUBE",
        "ÖRNEK İNŞAAT A.Ş.--HVL-CEP ŞUBE",
        "Para Transferi",
        "in",
        Decimal("500.00"),
        None,
        "ÖRNEK İNŞAAT A.Ş.",
    ),
    (
        "26.10.2026",
        "MUSTAFA ŞAHİN-5 nolu daire sözleşme peşinatı-FAST-100000003",
        "MUSTAFA ŞAHİN-5 nolu daire sözleşme peşinatı-FAST-100000003",
        "Para Transferi",
        "in",
        Decimal("180000.00"),
        5,
        "MUSTAFA ŞAHİN",
    ),
    (
        "15.10.2026",
        "ELİF YILDIZ-d:4 kentsel dönüşüm peşinat ödemesi-FAST-100000004",
        "ELİF YILDIZ-d:4 kentsel dönüşüm peşinat ödemesi-FAST-100000004",
        "Para Transferi",
        "in",
        Decimal("220000.00"),
        4,
        "ELİF YILDIZ",
    ),
]


def ensure_seed_data(db: Session) -> None:
    admin = db.query(User).filter(User.is_root_admin.is_(True)).first()
    if not admin:
        pwd_hash = (
            settings.ADMIN_PASSWORD_HASH.strip()
            if settings.ADMIN_PASSWORD_HASH.strip()
            else hash_password(settings.ADMIN_PASSWORD)
        )
        admin = User(
            name=settings.ADMIN_NAME,
            email=settings.ADMIN_EMAIL.strip().lower(),
            password_hash=pwd_hash,
            role="Yönetici (Tam Yetki)",
            status="Aktif",
            is_root_admin=True,
            permissions_json=json.dumps(ADMIN_PERMISSIONS),
            last_login_at=datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc),
        )
        db.add(admin)
        db.flush()

    if db.query(Site).count() > 0:
        db.commit()
        return

    site_a = Site(
        name="Örnek Şantiye A - Merkez Konutları",
        display_label="Merkez Mah. Ada 101 / Parsel 12 - Örnek Şantiye A",
        parcel_info="Ada 101 / Parsel 12",
        project_type="Kentsel Dönüşüm & Kat Karşılığı",
        location="Merkez Mah., İstanbul",
        start_date=date(2026, 10, 1),
        manager_name="Ahmet Yılmaz",
        bank_name="Garanti BBVA",
        bank_branch="Merkez Şubesi",
        account_no="100-0000001",
        iban="TR00 0000 0000 0000 0000 0000 01",
        account_title="Proje Ana Hesabı",
        status="Aktif",
        notes="Örnek kentsel dönüşüm şantiye projesi.",
    )
    site_b = Site(
        name="Örnek Şantiye B - Park Evleri",
        display_label="Örnek Şantiye B - Park Evleri (Yeni Proje)",
        parcel_info="Ada 204 / Parsel 8",
        project_type="Konut & Rezidans Projesi",
        location="Yenişehir, Ankara",
        start_date=date(2026, 12, 1),
        manager_name="Yönetici (Admin)",
        bank_name="Garanti BBVA",
        bank_branch="Yenişehir Şubesi",
        account_no="100-0000002",
        iban="TR00 0000 0000 0000 0000 0000 02",
        account_title="Proje Özel Hesabı",
        status="Aktif",
        notes="Örnek ikinci şantiye projesi.",
    )
    db.add_all([site_a, site_b])
    db.flush()

    apt_map_a = {}
    for floor, no, utype, facade, st, cust, total_p, paid_p, note in SEED_APARTMENTS_SITE_A:
        apt = Apartment(
            site_id=site_a.id,
            floor=floor,
            no=no,
            unit_type=utype,
            facade=facade,
            status=st,
            customer_name=cust,
            total_price=Decimal(str(total_p)),
            paid_amount=Decimal(str(paid_p)),
            contract_note=note,
        )
        db.add(apt)
        db.flush()
        apt_map_a[no] = apt

    for floor, no, utype, facade, st, cust, total_p, paid_p, note in SEED_APARTMENTS_SITE_B:
        db.add(
            Apartment(
                site_id=site_b.id,
                floor=floor,
                no=no,
                unit_type=utype,
                facade=facade,
                status=st,
                customer_name=cust,
                total_price=Decimal(str(total_p)),
                paid_amount=Decimal(str(paid_p)),
                contract_note=note,
            )
        )

    for dt_s, desc, raw_desc, cat, direction, amt, apt_no, cp in SEED_TRANSACTIONS_SITE_A:
        tx_dt = parse_turkish_date(dt_s)
        linked_apt = apt_map_a.get(apt_no) if apt_no else None
        dedup = compute_dedup_hash(
            tx_date=tx_dt,
            direction=direction,
            amount=amt,
            raw_description=raw_desc,
            occurrence=1,
        )
        db.add(
            Transaction(
                site_id=site_a.id,
                apartment_id=linked_apt.id if linked_apt else None,
                apartment_no=apt_no,
                tx_date=tx_dt,
                direction=direction,
                amount=amt,
                counterparty=cp,
                category=cat,
                description=desc,
                raw_description=raw_desc,
                source="seed",
                dedup_hash=dedup,
                created_by_id=admin.id,
            )
        )

    db.add(
        AuditLog(
            site_id=site_a.id,
            user_id=admin.id,
            user_name=admin.name,
            action="system.seed",
            entity_type="site",
            entity_id=str(site_a.id),
            summary="Örnek Şantiye A başlangıç daire ve hesap hareketi verileri oluşturuldu.",
        )
    )
    db.add(
        AuditLog(
            site_id=site_b.id,
            user_id=admin.id,
            user_name=admin.name,
            action="system.seed",
            entity_type="site",
            entity_id=str(site_b.id),
            summary="Örnek Şantiye B başlangıç verileri oluşturuldu.",
        )
    )
    db.commit()
