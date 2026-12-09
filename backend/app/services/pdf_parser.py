from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

import pdfplumber


TURKISH_LOWER_MAP = str.maketrans({
    "İ": "i",
    "I": "ı",
    "Ğ": "ğ",
    "Ü": "ü",
    "Ş": "ş",
    "Ö": "ö",
    "Ç": "ç",
})


def turkish_lower(text: str) -> str:
    return (text or "").translate(TURKISH_LOWER_MAP).lower()


def clean_multiline_text(raw: Optional[str]) -> str:
    if not raw:
        return ""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00ad", "-").replace("\ufffd", "-")
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return ""

    merged = lines[0]
    for nxt in lines[1:]:
        if merged.endswith("-") and not nxt.startswith(" "):
            merged = f"{merged}{nxt}"
        else:
            merged = f"{merged} {nxt}"

    merged = re.sub(r"\s+", " ", merged).strip()
    return merged


def normalize_for_dedup(description: str) -> str:
    cleaned = clean_multiline_text(description)
    lowered = turkish_lower(cleaned)
    # Normalize dash variants and collapse punctuation/whitespace differences
    lowered = re.sub(r"[–—−]", "-", lowered)
    lowered = re.sub(r"\s*-\s*", "-", lowered)
    lowered = re.sub(r"\s+", " ", lowered).strip()
    return lowered


def compute_dedup_hash(
    tx_date: date,
    direction: str,
    amount: Decimal,
    raw_description: str,
    occurrence: int = 1,
) -> str:
    amount_cents = int((Decimal(amount).quantize(Decimal("0.01"))) * 100)
    norm_desc = normalize_for_dedup(raw_description)
    payload = f"{tx_date.isoformat()}|{direction.lower()}|{amount_cents}|{norm_desc}|{occurrence}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_turkish_date(value: str) -> date:
    s = (value or "").strip()
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Geçersiz tarih formatı: {value!r}")


def format_turkish_date(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def parse_turkish_amount(raw: str) -> Tuple[str, Decimal]:
    """
    Parse Turkish formatted signed currency strings such as:
    '+221.050,00 TL' -> ('in', Decimal('221050.00'))
    '-1.539,59 TL'   -> ('out', Decimal('1539.59'))
    """
    s = (raw or "").strip()
    if not s:
        raise ValueError("Boş tutar alanı")

    direction = "in"
    if s.startswith("-"):
        direction = "out"
        s = s[1:].strip()
    elif s.startswith("+"):
        direction = "in"
        s = s[1:].strip()

    s = re.sub(r"(?i)\b(?:TL|TRY|USD|EUR)\b", "", s)
    s = s.replace("₺", "").replace(" ", "").strip()

    # Turkish format: dot is thousands separator, comma is decimal separator
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        # Handle integer with thousands dots e.g. '400.000'
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
            s = s.replace(".", "")

    try:
        dec = Decimal(s).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError(f"Geçersiz tutar formatı: {raw!r}") from exc

    if dec < 0:
        direction = "out"
        dec = abs(dec)

    return direction, dec


def extract_counterparty(description: str) -> str:
    """
    Extract person / organization name before the first '-' in description.
    Handles hyphenated surnames such as 'TARIQ AL-MANSOOR-BLOK 1 DAIRE 12 ...'.
    If no '-' exists (e.g. 'PARA ÇEKME'), returns the full cleaned description.
    """
    text = clean_multiline_text(description)
    if not text:
        return "Bilinmeyen"

    idx = text.find("-")
    if idx == -1:
        return text

    first_part = text[:idx].strip()
    rest = text[idx + 1 :]

    # Preserve compound surname prefixes like 'AL-MANSOOR' or 'EL-HASSAN'
    if re.search(r"(?:^|\s)(?:AL|EL)$", first_part, flags=re.IGNORECASE):
        second_idx = rest.find("-")
        if second_idx != -1:
            second_part = rest[:second_idx].strip()
            if second_part and " " not in second_part and len(second_part) <= 24:
                return f"{first_part}-{second_part}".strip()

    return first_part if first_part else text


def extract_apartment_no_hint(description: str) -> Optional[int]:
    """
    Optionally detect an apartment/unit number mentioned inside a Garanti BBVA description
    (e.g. '25 nolu dairenin', '13 nolu d.', 'DAİRE 16', 'd:14', '8Nolu daire', '8 NOLU BÖLÜM').
    """
    text = turkish_lower(clean_multiline_text(description))
    patterns = [
        r"\b(\d{1,3})\s*nolu\s*(?:daire|d\.|bölüm|bolum)",
        r"\b(?:daire|d\.)\s*(?:no)?\s*[:\.]?\s*(\d{1,3})\b",
        r"\bd\s*:\s*(\d{1,3})\b",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            num = int(m.group(1))
            if 1 <= num <= 500:
                return num
    return None


@dataclass
class ParsedRow:
    row_index: int
    tx_date: date
    counterparty: str
    description: str
    raw_description: str
    category: str
    direction: str
    amount: Decimal
    balance_after: Optional[Decimal]
    apartment_no: Optional[int]
    dedup_hash: str


@dataclass
class ParsedStatement:
    account_holder: Optional[str]
    account_no: Optional[str]
    branch: Optional[str]
    iban: Optional[str]
    period_start: Optional[date]
    period_end: Optional[date]
    reported_count: Optional[int]
    reported_balance: Optional[Decimal]
    rows: List[ParsedRow]


DATE_RE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
AMOUNT_RE = re.compile(r"^[+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*(?:TL|₺)?$", re.IGNORECASE)


def _extract_metadata(full_text: str) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "account_holder": None,
        "account_no": None,
        "branch": None,
        "iban": None,
        "period_start": None,
        "period_end": None,
        "reported_count": None,
        "reported_balance": None,
    }

    m_iban = re.search(r"IBAN\s*:\s*(TR\d{2}(?:\s*\d{4}){5}\s*\d{2})", full_text)
    if m_iban:
        meta["iban"] = re.sub(r"\s+", " ", m_iban.group(1)).strip()

    m_acc = re.search(r"Hesap\s+Numaras[ıi]\s*:\s*([0-9\s\-]+?)(?:\s+Kullan|$)", full_text, re.MULTILINE)
    if m_acc:
        meta["account_no"] = m_acc.group(1).strip()

    m_branch = re.search(r"Şube\s*:\s*(.+)$", full_text, re.MULTILINE)
    if m_branch:
        meta["branch"] = m_branch.group(1).strip()

    m_holder = re.search(r"Sayın\s+(.+?),\s+\d{1,2}\s+\w+\s+\d{4}", full_text)
    if m_holder:
        meta["account_holder"] = m_holder.group(1).strip()
    else:
        m_holder2 = re.search(r"Ad\s+Soyad\s*/\s*Unvan\s*:\s*(.+?)(?:Bakiye\s*:|$)", full_text, re.MULTILINE)
        if m_holder2:
            meta["account_holder"] = m_holder2.group(1).strip()

    m_period = re.search(
        r"(\d{2}[./]\d{2}[./]\d{4})\s*-\s*(\d{2}[./]\d{2}[./]\d{4})\s+(?:tarihleri|aralığında)",
        full_text,
    )
    if m_period:
        try:
            meta["period_start"] = parse_turkish_date(m_period.group(1))
            meta["period_end"] = parse_turkish_date(m_period.group(2))
        except ValueError:
            pass

    m_count = re.search(r"(\d+)\s+kayıt\s+bulunmuştur", full_text, re.IGNORECASE)
    if m_count:
        meta["reported_count"] = int(m_count.group(1))

    m_bal = re.search(r"Kullanılabilir\s+Bakiye\s*:\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*TL)", full_text)
    if not m_bal:
        m_bal = re.search(r"Bakiye\s*:\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*TL)", full_text)
    if m_bal:
        try:
            sign, val = parse_turkish_amount(m_bal.group(1))
            meta["reported_balance"] = -val if sign == "out" else val
        except ValueError:
            pass

    return meta


def _parse_table_rows(pdf: pdfplumber.PDF) -> List[Tuple[str, str, str, str, Optional[str]]]:
    extracted: List[Tuple[str, str, str, str, Optional[str]]] = []
    for page in pdf.pages:
        tables = page.extract_tables() or []
        for table in tables:
            for row in table:
                if not row or len(row) < 4:
                    continue
                c0 = clean_multiline_text(row[0])
                if not DATE_RE.match(c0):
                    continue
                c1 = clean_multiline_text(row[1])
                c2 = clean_multiline_text(row[2]) if len(row) > 2 else ""
                c3 = clean_multiline_text(row[3]) if len(row) > 3 else ""
                c4 = clean_multiline_text(row[4]) if len(row) > 4 else None
                if not AMOUNT_RE.match(c3):
                    continue
                extracted.append((c0, c1, c2, c3, c4))
    return extracted


def _parse_text_fallback(full_text: str) -> List[Tuple[str, str, str, str, Optional[str]]]:
    """
    Fallback parser when PDF tables are not bordered/detected by pdfplumber.extract_tables().
    Matches lines starting with DD.MM.YYYY and containing signed TL amounts.
    """
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    amount_pair_re = re.compile(
        r"(?P<label>Para Transferi|Para Çekme|Sigorta|EFT|Havale|FAST|Fatura Ödeme|Vergi Ödeme|Kredi|Diğer)?\s*"
        r"(?P<amount>[+-]\d{1,3}(?:\.\d{3})*,\d{2}\s*TL)\s+"
        r"(?P<balance>[+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*TL)\s*$"
    )
    results: List[Tuple[str, str, str, str, Optional[str]]] = []
    current: Optional[List[Any]] = None

    for line in lines:
        if re.match(r"^(?:T\. Garanti|Genel Müdürlük|Büyük Mükellefler|Mersis|www\.garanti|Tarih\s+Açıklama)", line):
            continue
        m_date = re.match(r"^(\d{2}\.\d{2}\.\d{4})\s*(.*)$", line)
        if m_date:
            if current and current[3]:
                results.append(tuple(current))
            dt_str = m_date.group(1)
            rest = m_date.group(2)
            m_amt = amount_pair_re.search(rest)
            if m_amt:
                desc = rest[: m_amt.start()].strip()
                label = (m_amt.group("label") or "Para Transferi").strip()
                amt = m_amt.group("amount").strip()
                bal = m_amt.group("balance").strip()
                current = [dt_str, desc, label, amt, bal]
            else:
                current = [dt_str, rest, "Para Transferi", "", None]
        elif current is not None:
            m_amt = amount_pair_re.search(line)
            if m_amt and not current[3]:
                extra_desc = line[: m_amt.start()].strip()
                if extra_desc:
                    current[1] = clean_multiline_text(f"{current[1]}\n{extra_desc}")
                if m_amt.group("label"):
                    current[2] = m_amt.group("label").strip()
                current[3] = m_amt.group("amount").strip()
                current[4] = m_amt.group("balance").strip()
            else:
                current[1] = clean_multiline_text(f"{current[1]}\n{line}")

    if current and current[3]:
        results.append(tuple(current))

    return results


def parse_garanti_pdf(pdf_path: str) -> ParsedStatement:
    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        meta = _extract_metadata(full_text)
        raw_rows = _parse_table_rows(pdf)
        if not raw_rows:
            raw_rows = _parse_text_fallback(full_text)

    if not raw_rows:
        raise ValueError(
            "PDF içinde okunabilir banka hesap hareketi bulunamadı. Lütfen geçerli bir Garanti BBVA hesap dökümü PDF'i yükleyin."
        )

    occurrence_counter: Dict[Tuple[str, str, int, str], int] = defaultdict(int)
    parsed_rows: List[ParsedRow] = []

    for idx, (date_str, desc_str, label_str, amt_str, bal_str) in enumerate(raw_rows, start=1):
        tx_date = parse_turkish_date(date_str)
        direction, amount = parse_turkish_amount(amt_str)
        balance_after: Optional[Decimal] = None
        if bal_str:
            try:
                b_dir, b_val = parse_turkish_amount(bal_str)
                balance_after = -b_val if b_dir == "out" else b_val
            except ValueError:
                balance_after = None

        cleaned_desc = clean_multiline_text(desc_str)
        counterparty = extract_counterparty(cleaned_desc)
        category = clean_multiline_text(label_str) or "Para Transferi"
        apartment_no = extract_apartment_no_hint(cleaned_desc)

        amount_cents = int(amount * 100)
        key = (tx_date.isoformat(), direction, amount_cents, normalize_for_dedup(cleaned_desc))
        occurrence_counter[key] += 1
        occ = occurrence_counter[key]

        dedup_hash = compute_dedup_hash(
            tx_date=tx_date,
            direction=direction,
            amount=amount,
            raw_description=cleaned_desc,
            occurrence=occ,
        )

        parsed_rows.append(
            ParsedRow(
                row_index=idx,
                tx_date=tx_date,
                counterparty=counterparty,
                description=cleaned_desc,
                raw_description=cleaned_desc,
                category=category,
                direction=direction,
                amount=amount,
                balance_after=balance_after,
                apartment_no=apartment_no,
                dedup_hash=dedup_hash,
            )
        )

    return ParsedStatement(
        account_holder=meta["account_holder"],
        account_no=meta["account_no"],
        branch=meta["branch"],
        iban=meta["iban"],
        period_start=meta["period_start"],
        period_end=meta["period_end"],
        reported_count=meta["reported_count"],
        reported_balance=meta["reported_balance"],
        rows=parsed_rows,
    )
