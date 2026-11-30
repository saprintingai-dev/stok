"""
CMJN (CMYK) PDF Ink Consumption Analyzer.

Renders PDF pages directly into the CMYK colorspace using PyMuPDF (fitz)
and computes per-channel ink coverage (%), Total Ink Coverage (TAC),
physical page area, and estimated ink consumption in milliliters (mL).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable, Iterable
import fitz  # PyMuPDF
import numpy as np


PT_TO_CM = 2.54 / 72.0

# Standard printer ink laydown presets (mL per m² at 100% single-channel coverage)
PRINTER_PRESETS: dict[str, dict] = {
    "inkjet_ecotank": {
        "label_fr": "Jet d'encre / EcoTank (Standard)",
        "label_ar": "طابعة حبر سائل / EcoTank (قياسي)",
        "label_en": "Inkjet / EcoTank (Standard)",
        "ml_per_m2": 10.0,
    },
    "large_format": {
        "label_fr": "Grand Format / Traceur (Éco-Solvant)",
        "label_ar": "طابعة كبيرة الحجم / Plotter (إيكو سولفنت)",
        "label_en": "Large Format / Plotter (Eco-Solvent)",
        "ml_per_m2": 12.0,
    },
    "sublimation": {
        "label_fr": "Sublimation",
        "label_ar": "سبليميشن (طباعة حرارية)",
        "label_en": "Sublimation",
        "ml_per_m2": 14.0,
    },
    "dtf": {
        "label_fr": "DTF (Direct-to-Film)",
        "label_ar": "طباعة DTF",
        "label_en": "DTF (Direct-to-Film)",
        "ml_per_m2": 16.0,
    },
    "digital_offset": {
        "label_fr": "Presse Numérique / Offset",
        "label_ar": "مطبعة رقمية / أوفست",
        "label_en": "Digital Press / Offset",
        "ml_per_m2": 8.0,
    },
}


@dataclass
class PageInkResult:
    page_number: int
    width_cm: float
    height_cm: float
    area_m2: float
    c_pct: float
    m_pct: float
    y_pct: float
    k_pct: float
    avg_tac_pct: float
    max_tac_pct: float
    c_ml: float
    m_ml: float
    y_ml: float
    k_ml: float
    total_ml: float


@dataclass
class FileInkResult:
    filename: str
    filepath: str
    page_count: int
    total_area_m2: float
    avg_c_pct: float
    avg_m_pct: float
    avg_y_pct: float
    avg_k_pct: float
    max_tac_pct: float
    c_ml: float
    m_ml: float
    y_ml: float
    k_ml: float
    total_ml: float
    pages: list[PageInkResult]
    error: str | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        return data


def compute_ink_ml(area_m2: float, coverage_pct: float, ml_per_m2: float) -> float:
    """Compute ink volume in mL for a given area (m²), coverage (0-100%), and laydown rate."""
    return area_m2 * (coverage_pct / 100.0) * ml_per_m2


def analyze_pdf_bytes(
    data: bytes,
    filename: str,
    dpi: int = 150,
    ml_per_m2: float = 10.0,
    filepath: str = "",
) -> FileInkResult:
    """Analyze a PDF from raw bytes and return per-page and file-level CMJN ink usage."""
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        return _error_result(filename, filepath, f"Impossible d'ouvrir le PDF: {exc}")

    return _analyze_document(doc, filename=filename, filepath=filepath, dpi=dpi, ml_per_m2=ml_per_m2)


def analyze_pdf_file(
    path: str | Path,
    dpi: int = 150,
    ml_per_m2: float = 10.0,
) -> FileInkResult:
    """Analyze a PDF file on disk and return per-page and file-level CMJN ink usage."""
    p = Path(path)
    if not p.exists() or not p.is_file():
        return _error_result(p.name, str(p), "Fichier introuvable")
    try:
        doc = fitz.open(str(p))
    except Exception as exc:
        return _error_result(p.name, str(p), f"Impossible d'ouvrir le PDF: {exc}")

    return _analyze_document(doc, filename=p.name, filepath=str(p), dpi=dpi, ml_per_m2=ml_per_m2)


def analyze_batch(
    paths: Iterable[str | Path],
    dpi: int = 150,
    ml_per_m2: float = 10.0,
    on_progress: Callable[[int, int, str], None] | None = None,
) -> list[FileInkResult]:
    """Analyze a sequence of PDF file paths."""
    path_list = [Path(p) for p in paths]
    total = len(path_list)
    results: list[FileInkResult] = []
    for idx, p in enumerate(path_list, start=1):
        if on_progress:
            on_progress(idx, total, p.name)
        results.append(analyze_pdf_file(p, dpi=dpi, ml_per_m2=ml_per_m2))
    return results


def _analyze_document(
    doc: fitz.Document,
    filename: str,
    filepath: str,
    dpi: int,
    ml_per_m2: float,
) -> FileInkResult:
    try:
        if doc.needs_pass:
            return _error_result(filename, filepath, "PDF protégé par mot de passe")

        page_count = len(doc)
        if page_count == 0:
            return _error_result(filename, filepath, "Le PDF ne contient aucune page")

        pages: list[PageInkResult] = []
        total_area_m2 = 0.0
        weighted_c = 0.0
        weighted_m = 0.0
        weighted_y = 0.0
        weighted_k = 0.0
        max_tac_overall = 0.0

        for idx in range(page_count):
            page = doc.load_page(idx)
            rect = page.rect
            width_cm = float(rect.width) * PT_TO_CM
            height_cm = float(rect.height) * PT_TO_CM
            area_m2 = (width_cm * height_cm) / 10000.0

            pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csCMYK, alpha=False)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 4)

            # Mean per channel normalized to 0..100%
            means_pct = (arr.mean(axis=(0, 1), dtype=np.float64) / 255.0) * 100.0
            c_pct, m_pct, y_pct, k_pct = (float(x) for x in means_pct)
            avg_tac_pct = c_pct + m_pct + y_pct + k_pct

            # Peak pixel TAC (sum of 4 channels in uint16 to avoid uint8 overflow)
            pixel_tac = arr.sum(axis=2, dtype=np.uint16)
            max_tac_pct = float(pixel_tac.max()) / 255.0 * 100.0
            if max_tac_pct > max_tac_overall:
                max_tac_overall = max_tac_pct

            c_ml = compute_ink_ml(area_m2, c_pct, ml_per_m2)
            m_ml = compute_ink_ml(area_m2, m_pct, ml_per_m2)
            y_ml = compute_ink_ml(area_m2, y_pct, ml_per_m2)
            k_ml = compute_ink_ml(area_m2, k_pct, ml_per_m2)
            total_ml = c_ml + m_ml + y_ml + k_ml

            pages.append(
                PageInkResult(
                    page_number=idx + 1,
                    width_cm=round(width_cm, 2),
                    height_cm=round(height_cm, 2),
                    area_m2=round(area_m2, 6),
                    c_pct=round(c_pct, 2),
                    m_pct=round(m_pct, 2),
                    y_pct=round(y_pct, 2),
                    k_pct=round(k_pct, 2),
                    avg_tac_pct=round(avg_tac_pct, 2),
                    max_tac_pct=round(max_tac_pct, 1),
                    c_ml=round(c_ml, 4),
                    m_ml=round(m_ml, 4),
                    y_ml=round(y_ml, 4),
                    k_ml=round(k_ml, 4),
                    total_ml=round(total_ml, 4),
                )
            )

            total_area_m2 += area_m2
            weighted_c += c_pct * area_m2
            weighted_m += m_pct * area_m2
            weighted_y += y_pct * area_m2
            weighted_k += k_pct * area_m2

        denom = total_area_m2 if total_area_m2 > 0 else 1.0
        avg_c_pct = weighted_c / denom
        avg_m_pct = weighted_m / denom
        avg_y_pct = weighted_y / denom
        avg_k_pct = weighted_k / denom

        c_ml_tot = sum(p.c_ml for p in pages)
        m_ml_tot = sum(p.m_ml for p in pages)
        y_ml_tot = sum(p.y_ml for p in pages)
        k_ml_tot = sum(p.k_ml for p in pages)
        total_ml_tot = c_ml_tot + m_ml_tot + y_ml_tot + k_ml_tot

        return FileInkResult(
            filename=filename,
            filepath=filepath,
            page_count=page_count,
            total_area_m2=round(total_area_m2, 6),
            avg_c_pct=round(avg_c_pct, 2),
            avg_m_pct=round(avg_m_pct, 2),
            avg_y_pct=round(avg_y_pct, 2),
            avg_k_pct=round(avg_k_pct, 2),
            max_tac_pct=round(max_tac_overall, 1),
            c_ml=round(c_ml_tot, 4),
            m_ml=round(m_ml_tot, 4),
            y_ml=round(y_ml_tot, 4),
            k_ml=round(k_ml_tot, 4),
            total_ml=round(total_ml_tot, 4),
            pages=pages,
        )
    finally:
        doc.close()


def _error_result(filename: str, filepath: str, message: str) -> FileInkResult:
    return FileInkResult(
        filename=filename,
        filepath=filepath,
        page_count=0,
        total_area_m2=0.0,
        avg_c_pct=0.0,
        avg_m_pct=0.0,
        avg_y_pct=0.0,
        avg_k_pct=0.0,
        max_tac_pct=0.0,
        c_ml=0.0,
        m_ml=0.0,
        y_ml=0.0,
        k_ml=0.0,
        total_ml=0.0,
        pages=[],
        error=message,
    )
