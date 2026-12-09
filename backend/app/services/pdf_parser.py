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

# Official TCMB EFT 5-digit bank codes embedded in Turkish IBANs: TRxx [BBBBB] ...
TR_IBAN_BANK_CODES: Dict[str, str] = {
    "00010": "T.C. Ziraat Bankası",
    "00012": "Halkbank",
    "00015": "VakıfBank",
    "00032": "TEB",
    "00046": "Akbank",
    "00059": "Şekerbank",
    "00062": "Garanti BBVA",
    "00064": "Türkiye İş Bankası",
    "00067": "Yapı Kredi",
    "00099": "ING Bank",
    "00103": "Fibabanka",
    "00111": "QNB / Enpara",
    "00123": "HSBC",
    "00124": "Alternatif Bank",
    "00125": "Burgan Bank",
    "00134": "DenizBank",
    "00135": "Anadolubank",
    "00143": "Aktif Bank",
    "00146": "Odea Bank",
    "00203": "Albaraka Türk",
    "00205": "Kuveyt Türk",
    "00206": "Türkiye Finans",
    "00209": "Ziraat Katılım",
    "00210": "Vakıf Katılım",
    "00211": "Emlak Katılım",
}

BANK_TEXT_PATTERNS: List[Tuple[str, str]] = [
    (r"enpara\.com|enpara", "Enpara.com"),
    (r"garanti\s*bbva|t\.\s*garanti\s*bankas", "Garanti BBVA"),
    (r"ziraat\s*katılım|ziraat\s*katilim", "Ziraat Katılım"),
    (r"ziraat\s*bankas|t\.c\.\s*ziraat", "T.C. Ziraat Bankası"),
    (r"türkiye\s*iş\s*bankas|turkiye\s*is\s*bankas|işbank|isbank", "Türkiye İş Bankası"),
    (r"yapı\s*(?:ve\s*)?kredi|yapi\s*(?:ve\s*)?kredi", "Yapı Kredi"),
    (r"akbank", "Akbank"),
    (r"vakıf\s*katılım|vakif\s*katilim", "Vakıf Katılım"),
    (r"vakıfbank|vakifbank|türkiye\s*vakıflar\s*bankas", "VakıfBank"),
    (r"halkbank|türkiye\s*halk\s*bankas", "Halkbank"),
    (r"qnb\s*(?:finans)?bank|qnb", "QNB Bank"),
    (r"denizbank", "DenizBank"),
    (r"kuveyt\s*türk|kuveyt\s*turk", "Kuveyt Türk"),
    (r"türk\s*ekonomi\s*bankas|\bteb\b", "TEB"),
    (r"ing\s*bank|ing\s*türkiye", "ING Bank"),
    (r"şekerbank|sekerbank", "Şekerbank"),
    (r"albaraka", "Albaraka Türk"),
    (r"türkiye\s*finans|turkiye\s*finans", "Türkiye Finans"),
    (r"fibabanka", "Fibabanka"),
    (r"odeabank|odea\s*bank", "Odea Bank"),
    (r"emlak\s*katılım|emlak\s*katilim", "Emlak Katılım"),
]

# Prefixes that are channel/transfer labels rather than person/organization names
GENERIC_PREFIXES = {
    "fast",
    "eft",
    "havale",
    "gelen fast",
    "giden fast",
    "gelen eft",
    "giden eft",
    "gelen havale",
    "giden havale",
    "mobil havale",
    "internet havale",
    "virman",
    "fast gelen",
    "fast giden",
    "eft gelen",
    "eft giden",
}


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


DATE_EXTRACT_RE = re.compile(r"(\d{2}[./-]\d{2}[./-]\d{4}|\d{4}-\d{2}-\d{2})")
DATE_CELL_RE = re.compile(
    r"^\s*(\d{2}[./-]\d{2}[./-]\d{4}|\d{4}-\d{2}-\d{2})(?:\s+\d{2}:\d{2}(?::\d{2})?)?\s*$"
)

# Signed or unsigned Turkish / standard currency amount with optional B/A indicator
AMOUNT_CELL_RE = re.compile(
    r"^\s*\(?\s*[+-]?\s*(?:TL|TRY|₺|USD|EUR)?\s*\d{1,3}(?:[.\s]\d{3})*,\d{2}\s*(?:TL|TRY|₺|USD|EUR)?\s*[+-]?\s*\)?(?:\s*\(?[BA]\)?)?\s*$",
    re.IGNORECASE,
)
# Also match US-formatted decimals like 1,250.50 or plain integers with TL like 500 TL
AMOUNT_ALT_RE = re.compile(
    r"^\s*\(?\s*[+-]?\s*(?:TL|TRY|₺)?\s*\d{1,3}(?:,\d{3})*\.\d{2}\s*(?:TL|TRY|₺)?\s*[+-]?\s*\)?(?:\s*\(?[BA]\)?)?\s*$",
    re.IGNORECASE,
)


def is_date_cell(value: str) -> bool:
    return bool(DATE_CELL_RE.match(clean_multiline_text(value)))


def is_amount_cell(value: str) -> bool:
    s = clean_multiline_text(value)
    if not s or s in ("-", "—", "–"):
        return False
    return bool(AMOUNT_CELL_RE.match(s) or AMOUNT_ALT_RE.match(s))


def parse_turkish_date(value: str) -> date:
    s = clean_multiline_text(value)
    m = DATE_EXTRACT_RE.search(s)
    token = m.group(1) if m else s
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(token, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Geçersiz tarih formatı: {value!r}")


def format_turkish_date(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def parse_turkish_amount(raw: str) -> Tuple[str, Decimal]:
    """
    Parse signed or unsigned Turkish (or standard) currency strings:
    '+221.050,00 TL' -> ('in', Decimal('221050.00'))
    '-1.539,59 TL'   -> ('out', Decimal('1539.59'))
    '1.500,00-'      -> ('out', Decimal('1500.00'))
    '(2.400,00)'     -> ('out', Decimal('2400.00'))
    '1.500,00 B'     -> ('out', Decimal('1500.00'))
    '1.500,00 A'     -> ('in', Decimal('1500.00'))
    """
    direction, dec, _has_explicit_sign = parse_turkish_amount_detailed(raw)
    return direction, dec


def parse_turkish_amount_detailed(raw: str) -> Tuple[str, Decimal, bool]:
    s = clean_multiline_text(raw)
    if not s:
        raise ValueError("Boş tutar alanı")

    direction = "in"
    has_explicit_sign = False

    # Check trailing (B)/(A) or B/A Borç/Alacak indicator
    m_ba = re.search(r"\s*\(?([BA])\)?\s*$", s, flags=re.IGNORECASE)
    if m_ba:
        flag = m_ba.group(1).upper()
        direction = "out" if flag == "B" else "in"
        has_explicit_sign = True
        s = s[: m_ba.start()].strip()

    # Accounting parentheses: (1.250,00)
    if s.startswith("(") and s.endswith(")"):
        direction = "out"
        has_explicit_sign = True
        s = s[1:-1].strip()

    # Leading or trailing sign
    if s.startswith("-"):
        direction = "out"
        has_explicit_sign = True
        s = s[1:].strip()
    elif s.startswith("+"):
        direction = "in"
        has_explicit_sign = True
        s = s[1:].strip()
    elif s.endswith("-"):
        direction = "out"
        has_explicit_sign = True
        s = s[:-1].strip()
    elif s.endswith("+"):
        direction = "in"
        has_explicit_sign = True
        s = s[:-1].strip()

    s = re.sub(r"(?i)\b(?:TL|TRY|USD|EUR)\b", "", s)
    s = s.replace("₺", "").replace(" ", "").strip()

    # Check again if sign was after currency symbol e.g. 'TL -1.500,00'
    if s.startswith("-"):
        direction = "out"
        has_explicit_sign = True
        s = s[1:].strip()
    elif s.startswith("+"):
        direction = "in"
        has_explicit_sign = True
        s = s[1:].strip()

    # Turkish format (1.234,56) vs US format (1,234.56)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
            s = s.replace(".", "")

    try:
        dec = Decimal(s).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError(f"Geçersiz tutar formatı: {raw!r}") from exc

    if dec < 0:
        direction = "out"
        has_explicit_sign = True
        dec = abs(dec)

    return direction, dec, has_explicit_sign


def extract_counterparty(description: str) -> str:
    """
    Extract person / organization name from transaction description:
    1. Garanti BBVA & standard Turkish format: text before the first '-'
       (preserving compound surname prefixes like 'AL-RAWI' / 'EL-...').
    2. If there is a labeled field like 'GÖNDEREN: ...' or 'ALICI: ...' (Akbank/Ziraat/İş Bankası),
       extracts the person/company name cleanly.
    3. If the text before the first '-' is a generic transfer label ('FAST', 'EFT', 'HAVALE', etc.),
       takes the next '-' segment as the counterparty.
    4. If no '-' exists (e.g. 'PARA ÇEKME'), returns the cleaned description.
    """
    text = clean_multiline_text(description)
    if not text:
        return "Bilinmeyen"

    # Explicit 'GÖNDEREN:' / 'ALICI:' / 'GÖNDEREN AD SOYAD:' markers used by Ziraat, Akbank, Halkbank, İş Bankası
    m_labeled = re.search(
        r"(?:GÖNDEREN|GONDEREN|ALICI|KARŞI\s*HESAP|KARSI\s*HESAP)\s*(?:AD[I]?\s*SOYAD[I]?|UNVAN[I]?)?\s*[:\-]\s*([^/\-,;\n]+)",
        text,
        flags=re.IGNORECASE,
    )
    if m_labeled:
        candidate = m_labeled.group(1).strip()
        if len(candidate) >= 2:
            return candidate

    idx = text.find("-")
    if idx == -1:
        return text

    first_part = text[:idx].strip()
    rest = text[idx + 1 :]

    # If the leading segment is a generic channel/transfer prefix (e.g., 'FAST - AHMET YILMAZ - KİRA')
    if turkish_lower(first_part) in GENERIC_PREFIXES and rest.strip():
        next_parts = [p.strip() for p in rest.split("-") if p.strip()]
        if next_parts:
            cand = next_parts[0]
            if not re.fullmatch(r"\d+", cand):
                return cand

    # Preserve compound surname prefixes like 'AL-RAWI' or 'EL-HASSAN'
    if re.search(r"(?:^|\s)(?:AL|EL)$", first_part, flags=re.IGNORECASE):
        second_idx = rest.find("-")
        if second_idx != -1:
            second_part = rest[:second_idx].strip()
            if second_part and " " not in second_part and len(second_part) <= 24:
                return f"{first_part}-{second_part}".strip()

    return first_part if first_part else text


def extract_apartment_no_hint(description: str) -> Optional[int]:
    """
    Optionally detect an apartment/unit number mentioned inside a bank description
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


def detect_bank_name(full_text: str, iban: Optional[str] = None) -> Optional[str]:
    if iban:
        compact = re.sub(r"\s+", "", iban).upper()
        if compact.startswith("TR") and len(compact) >= 9:
            code = compact[4:9]
            if code in TR_IBAN_BANK_CODES:
                # Special distinction between QNB and Enpara (both share 00111)
                if code == "00111" and re.search(r"enpara", full_text, re.IGNORECASE):
                    return "Enpara.com"
                return TR_IBAN_BANK_CODES[code]

    lower_text = turkish_lower(full_text)
    for pattern, bank_name in BANK_TEXT_PATTERNS:
        if re.search(pattern, lower_text, flags=re.IGNORECASE):
            return bank_name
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
    detected_bank: Optional[str] = None


@dataclass
class ColumnMap:
    date_col: int
    desc_col: Optional[int] = None
    category_col: Optional[int] = None
    channel_col: Optional[int] = None
    amount_col: Optional[int] = None
    debit_col: Optional[int] = None
    credit_col: Optional[int] = None
    dc_col: Optional[int] = None
    balance_col: Optional[int] = None


@dataclass
class RawExtractedTx:
    date_str: str
    description: str
    category: str
    direction: str
    amount: Decimal
    has_explicit_sign: bool
    balance_after: Optional[Decimal]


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
        "detected_bank": None,
    }

    # Match IBAN with or without spaces
    m_iban = re.search(r"(?:IBAN\s*[:\-]?\s*)?(TR\d{2}(?:\s*\d{4}){5}\s*\d{2})", full_text, re.IGNORECASE)
    if m_iban:
        compact = re.sub(r"\s+", "", m_iban.group(1)).upper()
        if len(compact) == 26:
            grouped = " ".join(compact[i : i + 4] for i in range(0, 24, 4)) + " " + compact[24:]
            meta["iban"] = grouped

    m_acc = re.search(
        r"Hesap\s+(?:Numaras[ıi]|No)\s*[:\-]\s*([0-9\s\-/]+?)(?:\s+Kullan|\s+Bakiye|$)",
        full_text,
        re.MULTILINE | re.IGNORECASE,
    )
    if m_acc:
        meta["account_no"] = m_acc.group(1).strip()

    m_branch = re.search(r"Şube(?:\s+Ad[ıi])?\s*[:\-]\s*(.+)$", full_text, re.MULTILINE | re.IGNORECASE)
    if m_branch:
        meta["branch"] = m_branch.group(1).strip()

    m_holder = re.search(r"Sayın\s+(.+?),\s+\d{1,2}\s+\w+\s+\d{4}", full_text)
    if m_holder:
        meta["account_holder"] = m_holder.group(1).strip()
    else:
        m_holder2 = re.search(
            r"(?:Ad\s+Soyad\s*/\s*Unvan|Hesap\s+Sahibi|Müşteri\s+Ad[ıi](?:\s*/\s*Unvan[ıi])?)\s*[:\-]\s*(.+?)(?:Bakiye\s*:|$)",
            full_text,
            re.MULTILINE | re.IGNORECASE,
        )
        if m_holder2:
            meta["account_holder"] = m_holder2.group(1).strip()

    m_period = re.search(
        r"(\d{2}[./-]\d{2}[./-]\d{4})\s*[-–]\s*(\d{2}[./-]\d{2}[./-]\d{4})",
        full_text,
    )
    if m_period:
        try:
            meta["period_start"] = parse_turkish_date(m_period.group(1))
            meta["period_end"] = parse_turkish_date(m_period.group(2))
        except ValueError:
            pass

    m_count = re.search(r"(\d+)\s+(?:kayıt|işlem|hareket)\s+bulun", full_text, re.IGNORECASE)
    if m_count:
        meta["reported_count"] = int(m_count.group(1))

    m_bal = re.search(
        r"(?:Kullanılabilir|Güncel|Son)\s+Bakiye\s*[:\-]\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*(?:TL|TRY|₺)?)",
        full_text,
        re.IGNORECASE,
    )
    if not m_bal:
        m_bal = re.search(
            r"\bBakiye\s*[:\-]\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2}\s*(?:TL|TRY|₺)?)",
            full_text,
            re.IGNORECASE,
        )
    if m_bal:
        try:
            sign, val = parse_turkish_amount(m_bal.group(1))
            meta["reported_balance"] = -val if sign == "out" else val
        except ValueError:
            pass

    meta["detected_bank"] = detect_bank_name(full_text, meta["iban"])
    return meta


def _detect_header_map(row: List[Optional[str]]) -> Optional[ColumnMap]:
    """
    Detect a bank table header row and dynamically map columns for ALL Turkish bank formats:
    Garanti BBVA, Ziraat, İş Bankası, Yapı Kredi, Akbank, VakıfBank, Halkbank,
    QNB / Enpara, TEB, DenizBank, Kuveyt Türk, ING, Şekerbank, etc.
    """
    cells = [turkish_lower(clean_multiline_text(c)) for c in row]
    if len(cells) < 3:
        return None

    date_col: Optional[int] = None
    valor_col: Optional[int] = None
    desc_col: Optional[int] = None
    category_col: Optional[int] = None
    channel_col: Optional[int] = None
    amount_col: Optional[int] = None
    debit_col: Optional[int] = None
    credit_col: Optional[int] = None
    dc_col: Optional[int] = None
    balance_col: Optional[int] = None

    for idx, h in enumerate(cells):
        if not h:
            continue
        # Date vs Valör
        if "valör" in h or "valor" in h:
            if valor_col is None:
                valor_col = idx
            continue
        if ("tarih" in h or h == "date") and date_col is None:
            date_col = idx
            continue

        # Ignore secondary extra balance columns like TEB's "ek hesap bakiyesi"
        if "ek hesap" in h and "bakiye" in h:
            continue

        # Balance
        if "bakiye" in h or "balance" in h:
            if balance_col is None:
                balance_col = idx
            continue

        # Separate Borç/Alacak indicator column (e.g. "B/A", "Borç/Alacak", "Yön")
        if h in ("b/a", "borç/alacak", "borc/alacak", "yön", "yon", "b / a"):
            dc_col = idx
            continue

        # Debit (Outgoing / Gider) column
        if any(k in h for k in ("borç", "borc", "çekilen", "cekilen", "çıkış", "cikis", "giden", "debit")):
            if "alacak" not in h and debit_col is None:
                debit_col = idx
                continue

        # Credit (Incoming / Gelir) column
        if any(k in h for k in ("alacak", "yatan", "giriş", "giris", "gelen", "yatırılan", "credit")):
            if "borç" not in h and "borc" not in h and credit_col is None:
                credit_col = idx
                continue

        # Single amount column (Tutar, İşlem Tutarı, Miktar)
        if any(k in h for k in ("tutar", "miktar", "amount")):
            if amount_col is None:
                amount_col = idx
            continue

        # Description column
        if any(k in h for k in ("açıklama", "aciklama", "detay", "description")):
            if desc_col is None:
                desc_col = idx
            continue

        # Category / Transaction Type (preferred over Kanal/Şube)
        if any(
            k in h
            for k in (
                "etiket",
                "hareket tip",
                "işlem tip",
                "islem tip",
                "işlem tür",
                "islem tur",
                "işlem ad",
                "islem ad",
                "işlem",
                "islem",
            )
        ):
            if "no" not in h and "saat" not in h and "tarih" not in h:
                if category_col is None:
                    category_col = idx
                continue

        # Channel / Branch column as secondary fallback for category
        if "kanal" in h or "şube" in h or "sube" in h:
            if channel_col is None:
                channel_col = idx
            continue

    if category_col is None:
        category_col = channel_col

    if date_col is None:
        date_col = valor_col

    has_money_col = (amount_col is not None) or (debit_col is not None and credit_col is not None)
    if date_col is None or not has_money_col:
        return None

    # If bank has only "İşlem Adı" and no separate "Açıklama", use it as description too
    if desc_col is None and category_col is not None:
        desc_col = category_col

    return ColumnMap(
        date_col=date_col,
        desc_col=desc_col,
        category_col=category_col,
        amount_col=amount_col,
        debit_col=debit_col,
        credit_col=credit_col,
        dc_col=dc_col,
        balance_col=balance_col,
    )


def _infer_column_map_heuristic(rows: List[List[Optional[str]]]) -> Optional[ColumnMap]:
    """
    Fallback when a table has no recognizable header row: infer column roles from data patterns.
    """
    data_rows = [r for r in rows if r and len(r) >= 3]
    if not data_rows:
        return None

    ncols = max(len(r) for r in data_rows)
    date_hits = [0] * ncols
    amt_hits = [0] * ncols
    text_lens = [0] * ncols

    for r in data_rows:
        for i, cell in enumerate(r):
            txt = clean_multiline_text(cell)
            if not txt:
                continue
            if is_date_cell(txt):
                date_hits[i] += 1
            elif is_amount_cell(txt):
                amt_hits[i] += 1
            else:
                text_lens[i] += len(txt)

    # Find date column
    date_candidates = [i for i, c in enumerate(date_hits) if c >= 1]
    if not date_candidates:
        return None
    date_col = date_candidates[0]

    # Find numeric currency columns
    amt_candidates = [i for i, c in enumerate(amt_hits) if c >= 1 and i != date_col]
    if not amt_candidates:
        return None

    balance_col: Optional[int] = None
    amount_col: Optional[int] = None
    debit_col: Optional[int] = None
    credit_col: Optional[int] = None

    if len(amt_candidates) == 1:
        amount_col = amt_candidates[0]
    elif len(amt_candidates) == 2:
        amount_col = amt_candidates[0]
        balance_col = amt_candidates[1]
    else:
        # 3+ numeric columns: check if two columns are mutually exclusive (Borç / Alacak)
        balance_col = amt_candidates[-1]
        c_a, c_b = amt_candidates[-3], amt_candidates[-2]
        both_filled = sum(
            1
            for r in data_rows
            if len(r) > c_b and is_amount_cell(r[c_a] or "") and is_amount_cell(r[c_b] or "")
        )
        if both_filled == 0:
            debit_col, credit_col = c_a, c_b
        else:
            amount_col = c_b

    used = {c for c in (date_col, balance_col, amount_col, debit_col, credit_col) if c is not None}
    text_candidates = sorted(
        [i for i in range(ncols) if i not in used and text_lens[i] > 0],
        key=lambda i: text_lens[i],
        reverse=True,
    )
    desc_col = text_candidates[0] if text_candidates else None
    category_col = text_candidates[1] if len(text_candidates) > 1 else None

    return ColumnMap(
        date_col=date_col,
        desc_col=desc_col,
        category_col=category_col,
        amount_col=amount_col,
        debit_col=debit_col,
        credit_col=credit_col,
        balance_col=balance_col,
    )


def _cell(row: List[Optional[str]], idx: Optional[int]) -> str:
    if idx is None or idx < 0 or idx >= len(row):
        return ""
    return clean_multiline_text(row[idx])


def _extract_from_tables(pdf: pdfplumber.PDF, table_settings: Optional[Dict[str, Any]] = None) -> List[RawExtractedTx]:
    extracted: List[RawExtractedTx] = []
    active_map: Optional[ColumnMap] = None

    for page in pdf.pages:
        tables = (
            page.extract_tables(table_settings=table_settings)
            if table_settings
            else page.extract_tables()
        ) or []
        for table in tables:
            if not table:
                continue

            table_map: Optional[ColumnMap] = None
            start_idx = 0
            for idx, row in enumerate(table[:5]):
                detected = _detect_header_map(row)
                if detected:
                    table_map = detected
                    active_map = detected
                    start_idx = idx + 1
                    break

            if table_map is None:
                if active_map is not None:
                    table_map = active_map
                else:
                    table_map = _infer_column_map_heuristic(table)
                start_idx = 0

            if table_map is None:
                continue

            for row in table[start_idx:]:
                if not row:
                    continue
                # Skip repeated header rows inside multi-page merged tables
                if _detect_header_map(row) is not None:
                    continue

                date_txt = _cell(row, table_map.date_col)
                desc_txt = _cell(row, table_map.desc_col)
                cat_txt = _cell(row, table_map.category_col) if table_map.category_col != table_map.desc_col else ""
                bal_txt = _cell(row, table_map.balance_col)

                # Skip summary/footer rows ("Toplam", "Devreden Bakiye", "Nakli Yekün")
                joined_lower = turkish_lower(" ".join(clean_multiline_text(c) for c in row if c))
                if any(k in joined_lower for k in ("devreden bakiye", "nakli yekün", "nakli yekun", "sayfa toplam")):
                    continue

                if not is_date_cell(date_txt):
                    # Multi-line wrapped description continuation row (no date & no amount)
                    has_any_amt = (
                        is_amount_cell(_cell(row, table_map.amount_col))
                        or is_amount_cell(_cell(row, table_map.debit_col))
                        or is_amount_cell(_cell(row, table_map.credit_col))
                    )
                    if not has_any_amt and desc_txt and extracted:
                        extracted[-1].description = clean_multiline_text(
                            f"{extracted[-1].description}\n{desc_txt}"
                        )
                    continue

                # Parse amount & direction
                direction = "in"
                amount: Optional[Decimal] = None
                has_explicit_sign = False

                if table_map.debit_col is not None and table_map.credit_col is not None:
                    d_str = _cell(row, table_map.debit_col)
                    c_str = _cell(row, table_map.credit_col)
                    d_val = Decimal("0.00")
                    c_val = Decimal("0.00")
                    if is_amount_cell(d_str):
                        _, d_val, _ = parse_turkish_amount_detailed(d_str)
                    if is_amount_cell(c_str):
                        _, c_val, _ = parse_turkish_amount_detailed(c_str)

                    if d_val > 0 and c_val == 0:
                        direction = "out"
                        amount = d_val
                        has_explicit_sign = True
                    elif c_val > 0 and d_val == 0:
                        direction = "in"
                        amount = c_val
                        has_explicit_sign = True
                    elif d_val > 0:
                        direction = "out"
                        amount = d_val
                        has_explicit_sign = True
                elif table_map.amount_col is not None:
                    a_str = _cell(row, table_map.amount_col)
                    if not is_amount_cell(a_str):
                        continue
                    direction, amount, has_explicit_sign = parse_turkish_amount_detailed(a_str)

                    # Separate B/A / Yön column overrides sign if present
                    dc_txt = turkish_lower(_cell(row, table_map.dc_col))
                    if dc_txt:
                        if dc_txt in ("b", "borç", "borc", "çıkış", "cikis", "giden", "-"):
                            direction = "out"
                            has_explicit_sign = True
                        elif dc_txt in ("a", "alacak", "giriş", "giris", "gelen", "+"):
                            direction = "in"
                            has_explicit_sign = True

                if amount is None or amount <= 0:
                    continue

                balance_after: Optional[Decimal] = None
                if is_amount_cell(bal_txt):
                    try:
                        b_dir, b_val, _ = parse_turkish_amount_detailed(bal_txt)
                        balance_after = -b_val if b_dir == "out" else b_val
                    except ValueError:
                        balance_after = None

                # Fallback description when bank only populated category/işlem adı
                final_desc = desc_txt or cat_txt or "Banka İşlemi"
                final_cat = cat_txt or _infer_category_from_text(final_desc)

                extracted.append(
                    RawExtractedTx(
                        date_str=date_txt,
                        description=final_desc,
                        category=final_cat,
                        direction=direction,
                        amount=amount,
                        has_explicit_sign=has_explicit_sign,
                        balance_after=balance_after,
                    )
                )

    return extracted


def _infer_category_from_text(desc: str) -> str:
    low = turkish_lower(desc)
    if "para çekme" in low or "atm çek" in low or "nakit çek" in low:
        return "Para Çekme"
    if "sigorta" in low or "poliçe" in low or "police" in low:
        return "Sigorta"
    if "vergi" in low or "harç" in low or "sgk" in low or "bsmv" in low:
        return "Vergi & Harç"
    if "pos" in low or "kart" in low:
        return "Kart / POS"
    if "masraf" in low or "komisyon" in low or "ücret" in low:
        return "Banka Masrafı"
    if any(k in low for k in ("fast", "eft", "havale", "virman", "transfer")):
        return "Para Transferi"
    return "Banka İşlemi"


def _parse_text_fallback(full_text: str) -> List[RawExtractedTx]:
    """
    Universal borderless text fallback for Turkish banks whose PDFs lack table grid lines.
    Detects lines starting with DD.MM.YYYY / DD/MM/YYYY (plus optional HH:MM) and trailing
    Turkish currency amounts (amount + running balance).
    """
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    skip_re = re.compile(
        r"^(?:T\.?\s*Garanti|T\.?C\.?\s*Ziraat|Türkiye\s+İş|Yapı\s+(?:ve\s+)?Kredi|Akbank|VakıfBank|"
        r"Halkbank|DenizBank|Kuveyt\s+Türk|QNB|Enpara|Genel\s+Müdürlük|Büyük\s+Mükellefler|Mersis|"
        r"www\.|Sayfa\s+\d+|Tarih\s+|İşlem\s+Tarihi|Devreden\s+Bakiye)",
        re.IGNORECASE,
    )

    # Matches signed or unsigned Turkish amounts like +221.050,00 TL, -35.000,00, 1.250,50 TRY
    amt_token_re = re.compile(
        r"(?:\(?\s*[+-]?\s*\d{1,3}(?:\.\d{3})*,\d{2}\s*(?:TL|TRY|₺)?\s*[+-]?\s*\)?(?:\s*\(?[BA]\)?)?)",
        re.IGNORECASE,
    )
    date_start_re = re.compile(
        r"^(\d{2}[./-]\d{2}[./-]\d{4})(?:\s+\d{2}:\d{2}(?::\d{2})?)?\s+(.*)$"
    )

    results: List[RawExtractedTx] = []
    current: Optional[Dict[str, Any]] = None

    def flush_current():
        nonlocal current
        if not current:
            return
        if current.get("amount") is not None and current["amount"] > 0:
            desc = clean_multiline_text(current["desc"]) or "Banka İşlemi"
            cat = current.get("cat") or _infer_category_from_text(desc)
            results.append(
                RawExtractedTx(
                    date_str=current["date"],
                    description=desc,
                    category=cat,
                    direction=current["direction"],
                    amount=current["amount"],
                    has_explicit_sign=current["has_explicit_sign"],
                    balance_after=current.get("balance"),
                )
            )
        current = None

    for line in lines:
        if skip_re.match(line):
            continue
        m_start = date_start_re.match(line)
        if m_start:
            flush_current()
            dt_str = m_start.group(1)
            rest = m_start.group(2).strip()
            # Remove optional second date (Valör) at the beginning of rest
            rest = re.sub(r"^\d{2}[./-]\d{2}[./-]\d{4}\s+", "", rest)
            matches = list(amt_token_re.finditer(rest))

            if len(matches) >= 2:
                m_amt, m_bal = matches[-2], matches[-1]
                d, amt, exp = parse_turkish_amount_detailed(m_amt.group(0))
                bd, bval, _ = parse_turkish_amount_detailed(m_bal.group(0))
                desc_part = rest[: m_amt.start()].strip()
                # If bank put Açıklama AFTER balance (e.g. İş Bankası / TEB)
                trailing_part = rest[m_bal.end() :].strip()
                if len(trailing_part) > len(desc_part):
                    desc_part = trailing_part
                current = {
                    "date": dt_str,
                    "desc": desc_part,
                    "cat": "",
                    "direction": d,
                    "amount": amt,
                    "has_explicit_sign": exp,
                    "balance": -bval if bd == "out" else bval,
                }
            elif len(matches) == 1:
                m_amt = matches[0]
                d, amt, exp = parse_turkish_amount_detailed(m_amt.group(0))
                desc_part = rest[: m_amt.start()].strip() or rest[m_amt.end() :].strip()
                current = {
                    "date": dt_str,
                    "desc": desc_part,
                    "cat": "",
                    "direction": d,
                    "amount": amt,
                    "has_explicit_sign": exp,
                    "balance": None,
                }
            else:
                current = {
                    "date": dt_str,
                    "desc": rest,
                    "cat": "",
                    "direction": "in",
                    "amount": None,
                    "has_explicit_sign": False,
                    "balance": None,
                }
        elif current is not None:
            matches = list(amt_token_re.finditer(line))
            if current["amount"] is None and matches:
                if len(matches) >= 2:
                    m_amt, m_bal = matches[-2], matches[-1]
                    d, amt, exp = parse_turkish_amount_detailed(m_amt.group(0))
                    bd, bval, _ = parse_turkish_amount_detailed(m_bal.group(0))
                    extra = line[: m_amt.start()].strip() or line[m_bal.end() :].strip()
                    if extra:
                        current["desc"] = f"{current['desc']}\n{extra}"
                    current["direction"] = d
                    current["amount"] = amt
                    current["has_explicit_sign"] = exp
                    current["balance"] = -bval if bd == "out" else bval
                else:
                    m_amt = matches[0]
                    d, amt, exp = parse_turkish_amount_detailed(m_amt.group(0))
                    extra = line[: m_amt.start()].strip() or line[m_amt.end() :].strip()
                    if extra:
                        current["desc"] = f"{current['desc']}\n{extra}"
                    current["direction"] = d
                    current["amount"] = amt
                    current["has_explicit_sign"] = exp
            else:
                current["desc"] = f"{current['desc']}\n{line}"

    flush_current()
    return results


def _reconcile_unsigned_directions(rows: List[RawExtractedTx]) -> None:
    """
    For banks that omit '+' / '-' signs on single-column Tutar statements,
    infer 'in'/'out' from running balance deltas between adjacent rows.
    Works for both descending (newest-first) and ascending (oldest-first) statements.
    """
    if len(rows) < 2:
        return
    if all(r.has_explicit_sign for r in rows):
        return

    dates = [parse_turkish_date(r.date_str) for r in rows]
    is_descending = dates[0] >= dates[-1]

    for i, r in enumerate(rows):
        if r.has_explicit_sign or r.balance_after is None:
            continue

        # In newest-first order, row i+1 is the previous balance before row i happened
        prev_idx = i + 1 if is_descending else i - 1
        if 0 <= prev_idx < len(rows) and rows[prev_idx].balance_after is not None:
            prev_bal = rows[prev_idx].balance_after
            delta = (r.balance_after - prev_bal).quantize(Decimal("0.01"))
            if abs(delta - r.amount) <= Decimal("0.02"):
                r.direction = "in"
                r.has_explicit_sign = True
            elif abs(delta + r.amount) <= Decimal("0.02"):
                r.direction = "out"
                r.has_explicit_sign = True


def parse_bank_statement_pdf(pdf_path: str) -> ParsedStatement:
    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        meta = _extract_metadata(full_text)

        # Try table extraction strategies in order of precision
        candidates: List[List[RawExtractedTx]] = []

        # Strategy 1: Default line-bordered table extraction (Garanti BBVA, Ziraat, Halkbank, etc.)
        t_default = _extract_from_tables(pdf)
        if t_default:
            candidates.append(t_default)

        # Strategy 2: Horizontal lines + text columns (Yapı Kredi, İş Bankası, Enpara, VakıfBank)
        if not t_default or (meta["reported_count"] and len(t_default) < meta["reported_count"]):
            t_hlines = _extract_from_tables(
                pdf,
                table_settings={
                    "vertical_strategy": "text",
                    "horizontal_strategy": "lines",
                    "snap_tolerance": 4,
                    "join_tolerance": 4,
                },
            )
            if t_hlines:
                candidates.append(t_hlines)

        # Strategy 3 & 4: Borderless text-table & regex line parser when bordered tables weren't found
        if not t_default:
            t_text = _extract_from_tables(
                pdf,
                table_settings={
                    "vertical_strategy": "text",
                    "horizontal_strategy": "text",
                    "min_words_horizontal": 2,
                },
            )
            if t_text:
                candidates.append(t_text)

            t_fallback = _parse_text_fallback(full_text)
            if t_fallback:
                candidates.append(t_fallback)

    if not candidates:
        raise ValueError(
            "PDF içinde okunabilir banka hesap hareketi bulunamadı. "
            "Lütfen metin katmanına sahip (taranmış görsel olmayan) bir banka hesap dökümü PDF'i yükleyin."
        )

    # Pick the strategy that extracted the most valid rows
    raw_rows = max(candidates, key=len)
    _reconcile_unsigned_directions(raw_rows)

    occurrence_counter: Dict[Tuple[str, str, int, str], int] = defaultdict(int)
    parsed_rows: List[ParsedRow] = []

    for idx, item in enumerate(raw_rows, start=1):
        tx_date = parse_turkish_date(item.date_str)
        cleaned_desc = clean_multiline_text(item.description)
        counterparty = extract_counterparty(cleaned_desc)
        category = clean_multiline_text(item.category) or _infer_category_from_text(cleaned_desc)
        apartment_no = extract_apartment_no_hint(cleaned_desc)

        amount_cents = int(item.amount * 100)
        key = (tx_date.isoformat(), item.direction, amount_cents, normalize_for_dedup(cleaned_desc))
        occurrence_counter[key] += 1
        occ = occurrence_counter[key]

        dedup_hash = compute_dedup_hash(
            tx_date=tx_date,
            direction=item.direction,
            amount=item.amount,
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
                direction=item.direction,
                amount=item.amount,
                balance_after=item.balance_after,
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
        detected_bank=meta["detected_bank"],
    )


# Backward-compatible alias
parse_garanti_pdf = parse_bank_statement_pdf
