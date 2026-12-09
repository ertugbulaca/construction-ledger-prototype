from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from app.services.pdf_parser import extract_counterparty, parse_garanti_pdf


SAMPLE_PDF = Path(__file__).parent / "fixtures" / "sample_statement.pdf"

EXPECTED_ROWS = [
    ("2026-12-04", "ÖRNEK İNŞAAT A.Ş.", "Para Transferi", "out", Decimal("35000.00"), None),
    ("2026-11-27", "AYŞE DEMİR", "Para Transferi", "in", Decimal("250000.00"), 8),
    ("2026-11-24", "PARA ÇEKME", "Para Çekme", "out", Decimal("400000.00"), None),
    ("2026-11-20", "Örnek Sigorta", "Sigorta", "out", Decimal("1250.50"), None),
    ("2026-11-17", "ZEYNEP ÇELİK", "Para Transferi", "in", Decimal("200000.00"), 6),
    ("2026-11-10", "ÖRNEK İNŞAAT A.Ş.", "Para Transferi", "in", Decimal("500.00"), None),
    ("2026-10-26", "MUSTAFA ŞAHİN", "Para Transferi", "in", Decimal("180000.00"), 5),
    ("2026-10-15", "ELİF YILDIZ", "Para Transferi", "in", Decimal("220000.00"), 4),
]


def test_parse_anonymized_sample_pdf():
    assert SAMPLE_PDF.exists(), f"Sample PDF missing at {SAMPLE_PDF}"
    parsed = parse_garanti_pdf(str(SAMPLE_PDF))

    assert parsed.iban == "TR00 0000 0000 0000 0000 0000 01"
    assert parsed.period_start == date(2026, 9, 5)
    assert parsed.period_end == date(2026, 12, 5)
    assert parsed.reported_count == 8
    assert parsed.reported_balance == Decimal("414249.50")

    assert len(parsed.rows) == 8

    for idx, (row, expected) in enumerate(zip(parsed.rows, EXPECTED_ROWS), start=1):
        exp_date, exp_cp, exp_cat, exp_dir, exp_amt, exp_apt = expected
        assert row.tx_date.isoformat() == exp_date, f"Row {idx} date mismatch"
        assert row.counterparty == exp_cp, f"Row {idx} counterparty mismatch"
        assert row.category == exp_cat, f"Row {idx} category mismatch"
        assert row.direction == exp_dir, f"Row {idx} direction mismatch"
        assert row.amount == exp_amt, f"Row {idx} amount mismatch"
        assert row.apartment_no == exp_apt, f"Row {idx} apartment hint mismatch"
        assert len(row.dedup_hash) == 64

    total_in = sum((r.amount for r in parsed.rows if r.direction == "in"), Decimal("0.00"))
    total_out = sum((r.amount for r in parsed.rows if r.direction == "out"), Decimal("0.00"))
    net_balance = total_in - total_out

    assert total_in == Decimal("850500.00")
    assert total_out == Decimal("436250.50")
    assert net_balance == Decimal("414249.50")


def test_counterparty_hyphenated_surname():
    assert extract_counterparty("TARIQ AL-MANSOOR-BLOK 1 DAIRE 12 TAKSIT") == "TARIQ AL-MANSOOR"
    assert extract_counterparty("PARA ÇEKME") == "PARA ÇEKME"
