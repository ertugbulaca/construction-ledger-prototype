from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import List, Sequence

from app.services.pdf_parser import _parse_text_fallback, parse_bank_statement_pdf


CUSTOM_CHAR_MAP = {
    "İ": 0x80,
    "ı": 0x81,
    "Ş": 0x82,
    "ş": 0x83,
    "Ğ": 0x84,
    "ğ": 0x85,
    "Ö": 0x86,
    "ö": 0x87,
    "Ü": 0x88,
    "ü": 0x89,
    "Ç": 0x8A,
    "ç": 0x8B,
}


def _encode_hex(text: str) -> str:
    out = bytearray()
    for ch in text:
        if ch in CUSTOM_CHAR_MAP:
            out.append(CUSTOM_CHAR_MAP[ch])
        else:
            code = ord(ch)
            out.append(code if 32 <= code <= 126 else ord("?"))
    return "<" + out.hex().upper() + ">"


def _build_cmap() -> bytes:
    entries = [f"<{c:02X}> <{c:04X}>" for c in range(32, 127)]
    entries += [f"<{b:02X}> <{ord(ch):04X}>" for ch, b in CUSTOM_CHAR_MAP.items()]
    blocks = []
    for i in range(0, len(entries), 100):
        chunk = entries[i : i + 100]
        blocks.append(f"{len(chunk)} beginbfchar\n" + "\n".join(chunk) + "\nendbfchar")
    return (
        "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
        "/CMapName /TestTurkishCMap def\n/CMapType 2 def\n"
        "1 begincodespacerange\n<20> <FF>\nendcodespacerange\n"
        + "\n".join(blocks)
        + "\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    ).encode("ascii")


def _make_bank_pdf(
    out_path: Path,
    header_lines: Sequence[str],
    col_x: Sequence[int],
    rows: Sequence[Sequence[str]],
    draw_vertical_lines: bool = True,
    draw_horizontal_lines: bool = True,
) -> Path:
    ops: List[str] = []

    def draw_text(x: float, y: float, text: str, size: float = 7.0):
        ops.append(f"BT /F1 {size} Tf {x:.1f} {y:.1f} Td {_encode_hex(text)} Tj ET")

    y_hdr = 805
    for line in header_lines:
        draw_text(25, y_hdr, line, 8.2)
        y_hdr -= 13

    top_y = y_hdr - 12
    row_h = 24
    bottom_y = top_y - len(rows) * row_h

    ops.append("0.5 w 0.6 0.6 0.6 RG")
    if draw_horizontal_lines:
        for i in range(len(rows) + 1):
            y = top_y - i * row_h
            ops.append(f"{col_x[0]} {y} m {col_x[-1]} {y} l S")
    if draw_vertical_lines:
        for x in col_x:
            ops.append(f"{x} {top_y} m {x} {bottom_y} l S")

    ops.append("0 0 0 rg")
    for r_idx, row in enumerate(rows):
        y_text = top_y - r_idx * row_h - 15
        for c_idx, cell in enumerate(row):
            if cell:
                draw_text(col_x[c_idx] + 3, y_text, cell, 6.6)

    content = ("\n".join(ops) + "\n").encode("ascii")
    cmap = _build_cmap()

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /FirstChar 32 /LastChar 139 /ToUnicode 5 0 R >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(cmap)} >>\nstream\n".encode("ascii") + cmap + b"endstream\nendobj\n",
        f"6 0 obj\n<< /Length {len(content)} >>\nstream\n".encode("ascii") + content + b"endstream\nendobj\n",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(buf))
        buf.extend(obj)
    xref = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    out_path.write_bytes(bytes(buf))
    return out_path


def test_ziraat_borc_alacak_layout(tmp_path: Path):
    pdf = _make_bank_pdf(
        tmp_path / "ziraat.pdf",
        header_lines=[
            "T.C. Ziraat Bankası A.Ş. - Hesap Hareketleri",
            "IBAN : TR00 0001 0000 0000 0000 0000 00",
        ],
        col_x=[20, 76, 132, 178, 355, 428, 502, 575],
        rows=[
            ["İşlem Tarihi", "Valör Tarihi", "Fiş No", "Açıklama", "Borç", "Alacak", "Bakiye"],
            ["05/12/2026", "05/12/2026", "9012", "GÖNDEREN: TEST KİŞİ / Daire 12 Peşinat", "", "150.000,00", "250.000,00"],
            ["03/12/2026", "03/12/2026", "8844", "ALICI: TEST ŞİRKET A.Ş. / Hakediş", "45.500,25", "", "100.000,00"],
        ],
    )
    parsed = parse_bank_statement_pdf(str(pdf))
    assert parsed.detected_bank == "T.C. Ziraat Bankası"
    assert len(parsed.rows) == 2
    assert parsed.rows[0].direction == "in"
    assert parsed.rows[0].amount == Decimal("150000.00")
    assert parsed.rows[0].counterparty == "TEST KİŞİ"
    assert parsed.rows[0].apartment_no == 12
    assert parsed.rows[1].direction == "out"
    assert parsed.rows[1].amount == Decimal("45500.25")
    assert parsed.rows[1].counterparty == "TEST ŞİRKET A.Ş."


def test_isbank_description_last_and_datetime_combined(tmp_path: Path):
    pdf = _make_bank_pdf(
        tmp_path / "isbank.pdf",
        header_lines=[
            "Türkiye İş Bankası A.Ş. - Hesap Özeti",
            "IBAN: TR00 0006 4000 0000 0000 0000 00",
        ],
        col_x=[20, 108, 170, 232, 306, 378, 575],
        rows=[
            ["Tarih/Saat", "Kanal/Şube", "İşlem Tipi", "İşlem Tutarı", "Bakiye", "Açıklama"],
            ["04.12.2026 14:22", "İşCep", "FAST", "+320.000,00 TL", "520.000,00 TL", "TEST KİŞİ-Daire 7 Taksit"],
            ["02.12.2026 09:10", "İnternet", "EFT", "-85.250,50 TL", "200.000,00 TL", "TEST ŞİRKET LTD-Malzeme Ödemesi"],
        ],
    )
    parsed = parse_bank_statement_pdf(str(pdf))
    assert parsed.detected_bank == "Türkiye İş Bankası"
    assert len(parsed.rows) == 2
    assert parsed.rows[0].tx_date.isoformat() == "2026-12-04"
    assert parsed.rows[0].direction == "in"
    assert parsed.rows[0].amount == Decimal("320000.00")
    assert parsed.rows[0].counterparty == "TEST KİŞİ"
    assert parsed.rows[0].category == "FAST"
    assert parsed.rows[0].apartment_no == 7
    assert parsed.rows[1].direction == "out"
    assert parsed.rows[1].amount == Decimal("85250.50")
    assert parsed.rows[1].counterparty == "TEST ŞİRKET LTD"


def test_yapikredi_horizontal_lines_only_no_vertical_borders(tmp_path: Path):
    pdf = _make_bank_pdf(
        tmp_path / "yapikredi.pdf",
        header_lines=[
            "Yapı ve Kredi Bankası A.Ş.",
            "IBAN: TR00 0006 7000 0000 0000 0000 00",
        ],
        col_x=[20, 82, 130, 190, 248, 430, 505, 575],
        rows=[
            ["Tarih", "Saat", "İşlem", "Kanal", "İşlem Açıklaması", "Tutar", "Bakiye"],
            ["01.12.2026", "11:05", "FAST", "Mobil", "TEST KİŞİ-5 nolu daire", "+180.000,00", "380.000,00"],
            ["29.11.2026", "16:40", "EFT", "Web", "TEST ŞİRKET A.Ş.-Kazı Bedeli", "-95.000,00", "200.000,00"],
        ],
        draw_vertical_lines=False,
        draw_horizontal_lines=True,
    )
    parsed = parse_bank_statement_pdf(str(pdf))
    assert parsed.detected_bank == "Yapı Kredi"
    assert len(parsed.rows) == 2
    assert parsed.rows[0].direction == "in"
    assert parsed.rows[0].amount == Decimal("180000.00")
    assert parsed.rows[0].counterparty == "TEST KİŞİ"
    assert parsed.rows[0].apartment_no == 5
    assert parsed.rows[1].direction == "out"
    assert parsed.rows[1].amount == Decimal("95000.00")


def test_enpara_and_teb_extra_balance_column(tmp_path: Path):
    enpara_pdf = _make_bank_pdf(
        tmp_path / "enpara.pdf",
        header_lines=[
            "Enpara.com Hesap Hareketleri",
            "IBAN: TR00 0011 1000 0000 0000 0000 00",
        ],
        col_x=[20, 85, 175, 410, 495, 575],
        rows=[
            ["Tarih", "Hareket Tipi", "Açıklama", "İşlem Tutarı", "Bakiye"],
            ["05.12.2026", "Gelen EFT", "FAST - TEST KİŞİ - Kapora", "50.000,00 TL", "150.000,00 TL"],
            ["04.12.2026", "Giden EFT", "TEST ŞİRKET A.Ş. - Malzeme", "-12.400,75 TL", "100.000,00 TL"],
        ],
    )
    p_enpara = parse_bank_statement_pdf(str(enpara_pdf))
    assert p_enpara.detected_bank == "Enpara.com"
    assert len(p_enpara.rows) == 2
    assert p_enpara.rows[0].direction == "in"
    assert p_enpara.rows[0].counterparty == "TEST KİŞİ"
    assert p_enpara.rows[1].direction == "out"
    assert p_enpara.rows[1].amount == Decimal("12400.75")

    # TEB with Ek Hesap Bakiyesi column + unsigned amounts inferred from running balance
    teb_pdf = _make_bank_pdf(
        tmp_path / "teb.pdf",
        header_lines=[
            "Türk Ekonomi Bankası (TEB) Hesap Özeti",
            "IBAN: TR00 0003 2000 0000 0000 0000 00",
        ],
        col_x=[20, 102, 172, 246, 322, 412, 575],
        rows=[
            ["Tarih/Saat", "İşlem Tutarı", "Bakiye", "Ek Hesap Bakiyesi", "İşlem Tipi", "Açıklama"],
            ["05.12.2026 10:00", "20.000,00", "80.000,00", "0,00", "Havale", "TEST KİŞİ-Tedarik Ödemesi"],
            ["04.12.2026 09:00", "100.000,00", "100.000,00", "0,00", "FAST", "TEST KİŞİ-Peşinat"],
        ],
    )
    p_teb = parse_bank_statement_pdf(str(teb_pdf))
    assert p_teb.detected_bank == "TEB"
    assert len(p_teb.rows) == 2
    # Row 0 balance dropped from 100.000 to 80.000 -> inferred as 'out'!
    assert p_teb.rows[0].direction == "out"
    assert p_teb.rows[0].amount == Decimal("20000.00")
    assert p_teb.rows[0].balance_after == Decimal("80000.00")
    assert p_teb.rows[1].direction == "in"
    assert p_teb.rows[1].amount == Decimal("100000.00")


def test_kuveytturk_yatan_cekilen_and_halkbank_ba_column(tmp_path: Path):
    kt_pdf = _make_bank_pdf(
        tmp_path / "kuveytturk.pdf",
        header_lines=[
            "Kuveyt Türk Katılım Bankası",
            "IBAN: TR00 0020 5000 0000 0000 0000 00",
        ],
        col_x=[20, 88, 355, 428, 502, 575],
        rows=[
            ["Tarih", "Açıklama", "Çekilen", "Yatan", "Bakiye"],
            ["03.12.2026", "TEST KİŞİ-D:14 Taksit", "", "75.000,00", "175.000,00"],
            ["01.12.2026", "PARA ÇEKME", "30.000,00", "", "100.000,00"],
        ],
    )
    p_kt = parse_bank_statement_pdf(str(kt_pdf))
    assert p_kt.detected_bank == "Kuveyt Türk"
    assert len(p_kt.rows) == 2
    assert p_kt.rows[0].direction == "in"
    assert p_kt.rows[0].amount == Decimal("75000.00")
    assert p_kt.rows[0].apartment_no == 14
    assert p_kt.rows[1].direction == "out"
    assert p_kt.rows[1].amount == Decimal("30000.00")

    halk_pdf = _make_bank_pdf(
        tmp_path / "halkbank.pdf",
        header_lines=[
            "Türkiye Halk Bankası A.Ş.",
            "IBAN: TR00 0001 2000 0000 0000 0000 00",
        ],
        col_x=[20, 88, 345, 425, 465, 575],
        rows=[
            ["İşlem Tarihi", "Açıklama", "Tutar", "B/A", "Bakiye"],
            ["02.12.2026", "TEST KİŞİ-Avans", "60.000,00", "A", "160.000,00"],
            ["01.12.2026", "SGK PRİM ÖDEMESİ", "18.500,00", "B", "100.000,00"],
        ],
    )
    p_halk = parse_bank_statement_pdf(str(halk_pdf))
    assert p_halk.detected_bank == "Halkbank"
    assert len(p_halk.rows) == 2
    assert p_halk.rows[0].direction == "in"
    assert p_halk.rows[0].amount == Decimal("60000.00")
    assert p_halk.rows[1].direction == "out"
    assert p_halk.rows[1].amount == Decimal("18500.00")


def test_borderless_text_aligned_statement(tmp_path: Path):
    pdf = _make_bank_pdf(
        tmp_path / "borderless.pdf",
        header_lines=[
            "Akbank Hesap Hareketleri",
            "IBAN: TR00 0004 6000 0000 0000 0000 00",
        ],
        col_x=[20, 115, 225, 430, 510, 575],
        rows=[
            ["Tarih", "İşlem Tipi", "Açıklama", "Tutar", "Bakiye"],
            ["05.12.2026", "FAST", "GÖNDEREN: TEST KİŞİ / Daire 8", "125.000,00", "225.000,00"],
            ["04.12.2026", "EFT", "ALICI: TEST ŞİRKET / Malzeme", "45.000,00", "100.000,00"],
        ],
        draw_vertical_lines=False,
        draw_horizontal_lines=False,
    )

    parsed = parse_bank_statement_pdf(str(pdf))
    assert parsed.detected_bank == "Akbank"
    assert len(parsed.rows) == 2
    assert parsed.rows[0].counterparty == "TEST KİŞİ"
    assert parsed.rows[0].apartment_no == 8
    assert parsed.rows[1].counterparty == "TEST ŞİRKET"


def test_plain_text_fallback_keeps_multiline_descriptions():
    rows = _parse_text_fallback(
        "05.12.2026 FAST - TEST KİŞİ\n"
        "Daire 8 peşinat\n"
        "125.000,00 TL 225.000,00 TL\n"
        "04.12.2026 EFT - DEMİR LTD\n"
        "-45.000,00 TL 100.000,00 TL"
    )

    assert len(rows) == 2
    assert rows[0].description == "FAST - TEST KİŞİ Daire 8 peşinat"
    assert rows[0].amount == Decimal("125000.00")
    assert rows[1].direction == "out"
    assert rows[1].amount == Decimal("45000.00")
