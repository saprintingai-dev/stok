"""
Tkinter / ttk Tab Module for PDF Master CMJN (mL) Ink Calculator,
designed to match Smart Speed Manager (SSM) on both Windows and macOS.
"""

from __future__ import annotations

import csv
import platform
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from ink_analyzer import PRINTER_PRESETS, FileInkResult, analyze_pdf_file

BG_APP = "#f4f6f9"
BG_CARD = "#ffffff"
BG_SIDEBAR = "#ffffff"
NAVY_DARK = "#132f53"
NAVY_HOVER = "#1e3a5f"
BLUE_SOFT = "#eff6ff"
BLUE_BORDER = "#bfdbfe"
BORDER_COLOR = "#e2e8f0"
INPUT_BORDER = "#cbd5e1"
TEXT_MAIN = "#0f172a"
TEXT_MUTED = "#64748b"
COLOR_PRIMARY = "#2563eb"
COLOR_BLUE_DARK = "#1d4ed8"
COLOR_SALE = "#059669"
COLOR_SALE_BG = "#ecfdf5"
COLOR_SALE_BORDER = "#a7f3d0"
COLOR_BUY = "#dc2626"
COLOR_BUY_BG = "#fef2f2"
COLOR_BUY_BORDER = "#fecaca"
COLOR_VENTES = "#ea580c"
COLOR_VENTES_BG = "#fff7ed"
COLOR_VENTES_BORDER = "#fed7aa"
FONT_FAMILY = "Helvetica Neue" if platform.system() == "Darwin" else "Segoe UI"


class PdfFlatButton(tk.Label):
    """Cross-platform button using tk.Label so bg/fg colors render properly on macOS and Windows."""

    def __init__(self, master=None, command=None, activebackground=None, activeforeground=None, relief=None, **kwargs):
        self._command = command
        self._enabled = True
        kwargs.setdefault("cursor", "hand2")
        super().__init__(master, **kwargs)
        self.bind("<Button-1>", self._on_click)

    def _on_click(self, event=None):
        if self._enabled and self._command is not None:
            self._command()

    def configure(self, cnf=None, **kwargs):
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        if "state" in kwargs:
            st = kwargs.pop("state")
            self._enabled = st != "disabled"
            kwargs["cursor"] = "arrow" if not self._enabled else "hand2"
        kwargs.pop("activebackground", None)
        kwargs.pop("activeforeground", None)
        kwargs.pop("relief", None)
        return super().configure(cnf, **kwargs)

    config = configure


PDF_TRANSLATIONS = {
    "title": {"fr": "PDF Master — Calculateur d'Encre CMJN (mL)", "ar": "PDF Master — حاسبة استهلاك الحبر CMJN (mL)"},
    "sub": {"fr": "Analyse CMJN page par page", "ar": "تحليل استهلاك الحبر صفحة بصفحة"},
    "preset_lbl": {"fr": "Type d'imprimante", "ar": "نوع الطابعة"},
    "custom_preset": {"fr": "Personnalisé", "ar": "مخصص"},
    "ml_m2_lbl": {"fr": "Débit (mL / m²)", "ar": "معدل الحبر (mL / m²)"},
    "dpi_lbl": {"fr": "Précision (DPI)", "ar": "الدقة (DPI)"},
    "copies_lbl": {"fr": "Copies", "ar": "عدد النسخ"},
    "price_lbl": {"fr": "Prix / mL", "ar": "سعر الـ mL"},
    "add_pdfs": {"fr": "+ Ajouter des PDF", "ar": "+ إضافة ملفات PDF"},
    "scan_folder": {"fr": "Scanner un dossier", "ar": "فحص مجلد كامل"},
    "del_selected": {"fr": "Supprimer sélection", "ar": "حذف المحدد"},
    "clear_all": {"fr": "Tout effacer", "ar": "مسح الكل"},
    "export_xlsx": {"fr": "Exporter Excel (.xlsx)", "ar": "تصدير Excel (.xlsx)"},
    "export_csv": {"fr": "Exporter CSV", "ar": "تصدير CSV"},
    "send_stock": {"fr": "Envoyer vers Stock (Vente)", "ar": "إرسال إلى المخزون (مبيعة)"},
    "kpi_files": {"fr": "FICHIERS & PAGES", "ar": "الملفات والصفحات"},
    "kpi_ink": {"fr": "ENCRE TOTALE (mL)", "ar": "إجمالي الحبر (mL)"},
    "kpi_cost": {"fr": "COÛT ESTIMÉ", "ar": "التكلفة التقديرية"},
    "ready": {"fr": "Prêt", "ar": "جاهز"},
    "analyzing": {"fr": "Analyse", "ar": "جاري التحليل"},
    "done": {"fr": "Terminé", "ar": "اكتمل"},
    "col_file": {"fr": "Fichier PDF", "ar": "ملف PDF"},
    "col_pages": {"fr": "Pages", "ar": "الصفحات"},
    "col_area": {"fr": "Surface (m²)", "ar": "المساحة (m²)"},
    "col_c": {"fr": "C (mL)", "ar": "C (mL)"},
    "col_m": {"fr": "M (mL)", "ar": "M (mL)"},
    "col_y": {"fr": "Y (mL)", "ar": "Y (mL)"},
    "col_k": {"fr": "K (mL)", "ar": "K (mL)"},
    "col_tot": {"fr": "Total (mL)", "ar": "الإجمالي (mL)"},
    "col_cost": {"fr": "Coût", "ar": "التكلفة"},
    "col_tac": {"fr": "TAC Max %", "ar": "أقصى تغطية %"},
    "hint_dbl": {"fr": "Double-cliquez sur une ligne pour voir le détail page par page", "ar": "انقر مرتين على أي سطر لعرض تفاصيل كل صفحة"},
    "no_pdf": {"fr": "Aucun fichier PDF trouvé dans ce dossier.", "ar": "لم يتم العثور على أي ملف PDF في هذا المجلد."},
    "no_data": {"fr": "Aucune donnée à exporter.", "ar": "لا توجد بيانات للتصدير."},
    "select_one": {"fr": "Sélectionnez un fichier PDF dans la liste.", "ar": "اختر ملف PDF من القائمة أولاً."},
    "err": {"fr": "Erreur", "ar": "خطأ"},
    "ok": {"fr": "Succès", "ar": "تم"},
    "export_ok": {"fr": "Fichier exporté avec succès.", "ar": "تم التصدير بنجاح."},
    "pages_win": {"fr": "Détail par page", "ar": "تفاصيل الصفحات"},
}


class PdfInkFrame(tk.Frame):
    """Embedded PDF Master CMJN tab frame."""

    def __init__(self, master, lang: str = "fr", on_send_to_stock=None):
        super().__init__(master, bg=BG_APP)
        self.lang = lang
        self.on_send_to_stock = on_send_to_stock

        self.results: list[FileInkResult] = []
        self.base_ml_per_m2: float = 10.0
        self.is_busy: bool = False

        self.ml_var = tk.StringVar(value="10.0")
        self.dpi_var = tk.StringVar(value="150")
        self.copies_var = tk.StringVar(value="1")
        self.price_var = tk.StringVar(value="0")

        self.shell = None
        self._build_ui()
        self._refresh_totals()

    def t(self, key: str) -> str:
        return PDF_TRANSLATIONS[key]["ar" if self.lang == "ar" else "fr"]

    def set_language(self, lang: str):
        self.lang = lang
        self._build_ui()
        self._render_table()
        self._refresh_totals()

    def _get_float(self, var: tk.StringVar, default: float, min_val: float = 0.0) -> float:
        try:
            return max(min_val, float(var.get().strip().replace(",", ".")))
        except ValueError:
            return default

    def _get_int(self, var: tk.StringVar, default: int, min_val: int = 1) -> int:
        try:
            return max(min_val, int(var.get().strip()))
        except ValueError:
            return default

    def _build_ui(self):
        if self.shell is not None:
            self.shell.destroy()

        is_rtl = self.lang == "ar"
        sb_side = "right" if is_rtl else "left"
        main_side = "left" if is_rtl else "right"
        anchor_dir = "e" if is_rtl else "w"
        flow_start = "right" if is_rtl else "left"
        flow_end = "left" if is_rtl else "right"

        self.shell = tk.Frame(self, bg=BG_APP)
        self.shell.pack(fill="both", expand=True)

        # Left/Right Sidebar
        sidebar = tk.Frame(
            self.shell,
            bg=BG_SIDEBAR,
            width=270,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        sidebar.pack(side=sb_side, fill="y")
        sidebar.pack_propagate(False)

        sb = tk.Frame(sidebar, bg=BG_SIDEBAR, padx=16, pady=16)
        sb.pack(fill="both", expand=True)

        tk.Label(sb, text="PDF Master CMJN", bg=BG_SIDEBAR, fg=NAVY_DARK, font=(FONT_FAMILY, 13, "bold")).pack(
            anchor=anchor_dir
        )
        tk.Label(sb, text=self.t("sub"), bg=BG_SIDEBAR, fg=TEXT_MUTED, font=(FONT_FAMILY, 9)).pack(
            anchor=anchor_dir, pady=(0, 12)
        )

        # Preset
        tk.Label(sb, text=self.t("preset_lbl"), bg=BG_SIDEBAR, fg=TEXT_MUTED, font=(FONT_FAMILY, 8, "bold")).pack(
            anchor=anchor_dir, pady=(0, 3)
        )
        label_key = "label_ar" if is_rtl else "label_fr"
        self.preset_map = {
            f"{info[label_key]} ({info['ml_per_m2']} mL/m²)": info["ml_per_m2"]
            for info in PRINTER_PRESETS.values()
        }
        self.preset_map[self.t("custom_preset")] = None
        preset_keys = list(self.preset_map.keys())
        self.preset_var = tk.StringVar(value=preset_keys[0])
        self.preset_combo = ttk.Combobox(
            sb, textvariable=self.preset_var, values=preset_keys, state="readonly", style="Modern.TCombobox"
        )
        self.preset_combo.pack(fill="x", pady=(0, 10))
        self.preset_combo.bind("<<ComboboxSelected>>", self._on_preset_change)

        # Inputs grid
        grid = tk.Frame(sb, bg=BG_SIDEBAR)
        grid.pack(fill="x", pady=(0, 10))
        grid.columnconfigure((0, 1), weight=1)

        self._add_labeled_entry(grid, 0, 0, self.t("ml_m2_lbl"), self.ml_var, padx=(0, 5))
        self._add_labeled_combo(grid, 0, 1, self.t("dpi_lbl"), self.dpi_var, ["72", "100", "150", "200", "300"], padx=(5, 0))
        self._add_labeled_entry(grid, 1, 0, self.t("copies_lbl"), self.copies_var, padx=(0, 5))
        self._add_labeled_entry(grid, 1, 1, self.t("price_lbl"), self.price_var, padx=(5, 0))

        tk.Frame(sb, bg=BORDER_COLOR, height=1).pack(fill="x", pady=8)

        self.btn_add_files = PdfFlatButton(
            sb,
            text=self.t("add_pdfs"),
            command=self._pick_files,
            bg=COLOR_PRIMARY,
            fg="white",
            font=(FONT_FAMILY, 9, "bold"),
            pady=8,
        )
        self.btn_add_files.pack(fill="x", pady=(0, 6))

        self.btn_scan_folder = PdfFlatButton(
            sb,
            text=self.t("scan_folder"),
            command=self._pick_folder,
            bg=NAVY_DARK,
            fg="white",
            font=(FONT_FAMILY, 9, "bold"),
            pady=7,
        )
        self.btn_scan_folder.pack(fill="x", pady=(0, 6))

        if self.on_send_to_stock is not None:
            PdfFlatButton(
                sb,
                text=self.t("send_stock"),
                command=self._send_selected_to_stock,
                bg=COLOR_SALE,
                fg="white",
                font=(FONT_FAMILY, 9, "bold"),
                pady=7,
            ).pack(fill="x", pady=(0, 6))

        tk.Frame(sb, bg=BORDER_COLOR, height=1).pack(fill="x", pady=8)

        for lbl_key, cmd, fg_c in [
            ("export_xlsx", self._export_excel, COLOR_SALE),
            ("export_csv", self._export_csv, NAVY_DARK),
            ("del_selected", self._remove_selected, COLOR_BUY),
            ("clear_all", self._clear_all, TEXT_MUTED),
        ]:
            PdfFlatButton(
                sb,
                text=self.t(lbl_key),
                command=cmd,
                bg=BG_CARD,
                fg=fg_c,
                font=(FONT_FAMILY, 9, "bold"),
                highlightthickness=1,
                highlightbackground=BORDER_COLOR,
                pady=6,
            ).pack(fill="x", pady=(0, 6))

        # Progress & status at bottom of sidebar
        bottom = tk.Frame(sb, bg=BG_SIDEBAR)
        bottom.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 4))
        self.lbl_status = tk.Label(bottom, text=self.t("ready"), bg=BG_SIDEBAR, fg=TEXT_MUTED, font=(FONT_FAMILY, 8))
        self.lbl_status.pack(anchor=anchor_dir)

        # Main Area
        main = tk.Frame(self.shell, bg=BG_APP, padx=20, pady=16)
        main.pack(side=main_side, fill="both", expand=True)

        top_bar = tk.Frame(main, bg=BG_APP)
        top_bar.pack(fill="x", pady=(0, 10))
        tk.Label(top_bar, text=self.t("title"), bg=BG_APP, fg=TEXT_MAIN, font=(FONT_FAMILY, 15, "bold")).pack(
            side=flow_start
        )
        tk.Label(top_bar, text=self.t("hint_dbl"), bg=BG_APP, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(
            side=flow_end, pady=4
        )

        # 3 Summary KPI Cards
        cards = tk.Frame(main, bg=BG_APP)
        cards.pack(fill="x", pady=(0, 10))
        cards.columnconfigure((0, 1, 2), weight=1)

        self.lbl_kpi_files, self.lbl_kpi_files_sub = self._kpi_card(
            cards, self.t("kpi_files"), 2 if is_rtl else 0, BLUE_SOFT, BLUE_BORDER, COLOR_PRIMARY, COLOR_BLUE_DARK, anchor_dir
        )
        self.lbl_kpi_ink, self.lbl_kpi_ink_sub = self._kpi_card(
            cards, self.t("kpi_ink"), 1, COLOR_VENTES_BG, COLOR_VENTES_BORDER, COLOR_VENTES, COLOR_VENTES, anchor_dir
        )
        self.lbl_kpi_cost, self.lbl_kpi_cost_sub = self._kpi_card(
            cards, self.t("kpi_cost"), 0 if is_rtl else 2, COLOR_SALE_BG, COLOR_SALE_BORDER, COLOR_SALE, COLOR_SALE, anchor_dir
        )

        # Table
        table_card = tk.Frame(main, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        cols = ("file", "pages", "area", "c", "m", "y", "k", "total", "cost", "tac")
        if is_rtl:
            cols = tuple(reversed(cols))

        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", style="Modern.Treeview")
        col_meta = {
            "file": (self.t("col_file"), 230, "w" if not is_rtl else "e"),
            "pages": (self.t("col_pages"), 60, "center"),
            "area": (self.t("col_area"), 85, "center"),
            "c": (self.t("col_c"), 70, "center"),
            "m": (self.t("col_m"), 70, "center"),
            "y": (self.t("col_y"), 70, "center"),
            "k": (self.t("col_k"), 70, "center"),
            "total": (self.t("col_tot"), 85, "center"),
            "cost": (self.t("col_cost"), 80, "center"),
            "tac": (self.t("col_tac"), 80, "center"),
        }
        for c in cols:
            title, w, anc = col_meta[c]
            self.tree.heading(c, text=title)
            self.tree.column(c, width=w, anchor=anc)

        self.tree.tag_configure("warn", background=COLOR_BUY_BG, foreground=COLOR_BUY)
        self.tree.tag_configure("ok", background=BG_CARD, foreground=TEXT_MAIN)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Delete>", lambda e: self._remove_selected())

        sb_tree = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview, style="Modern.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb_tree.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb_tree.pack(side="right", fill="y")

    def _add_labeled_entry(self, parent, row, col, label, var, padx):
        box = tk.Frame(parent, bg=BG_SIDEBAR)
        box.grid(row=row, column=col, sticky="ew", padx=padx, pady=(0, 6))
        tk.Label(box, text=label, bg=BG_SIDEBAR, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor="w")
        ent = tk.Entry(
            box,
            textvariable=var,
            font=(FONT_FAMILY, 9),
            justify="center",
            bg=BG_CARD,
            fg=TEXT_MAIN,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INPUT_BORDER,
            highlightcolor=NAVY_DARK,
        )
        ent.pack(fill="x", ipady=4)
        ent.bind("<KeyRelease>", lambda e: self._on_params_change())

    def _add_labeled_combo(self, parent, row, col, label, var, values, padx):
        box = tk.Frame(parent, bg=BG_SIDEBAR)
        box.grid(row=row, column=col, sticky="ew", padx=padx, pady=(0, 6))
        tk.Label(box, text=label, bg=BG_SIDEBAR, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor="w")
        cb = ttk.Combobox(box, textvariable=var, values=values, state="readonly", style="Modern.TCombobox")
        cb.pack(fill="x")

    def _kpi_card(self, parent, title, col, bg, border, fg_title, fg_val, anchor_dir):
        card = tk.Frame(parent, bg=bg, highlightbackground=border, highlightthickness=1, padx=14, pady=8)
        card.grid(row=0, column=col, sticky="ew", padx=5)
        tk.Label(card, text=title, bg=bg, fg=fg_title, font=(FONT_FAMILY, 8, "bold")).pack(anchor=anchor_dir)
        lbl_val = tk.Label(card, text="0", bg=bg, fg=fg_val, font=(FONT_FAMILY, 14, "bold"))
        lbl_val.pack(anchor=anchor_dir, pady=(1, 1))
        lbl_sub = tk.Label(card, text="", bg=bg, fg=TEXT_MUTED, font=(FONT_FAMILY, 8))
        lbl_sub.pack(anchor=anchor_dir)
        return lbl_val, lbl_sub

    def _on_preset_change(self, event=None):
        val = self.preset_map.get(self.preset_var.get())
        if val is not None:
            self.ml_var.set(str(val))
            self._on_params_change()

    def _on_params_change(self):
        self._render_table()
        self._refresh_totals()

    def _scale_factor(self) -> tuple[float, float, int, float]:
        current_ml = self._get_float(self.ml_var, 10.0, 0.1)
        copies = self._get_int(self.copies_var, 1, 1)
        price = self._get_float(self.price_var, 0.0, 0.0)
        ml_scale = current_ml / (self.base_ml_per_m2 or 10.0)
        scale = ml_scale * copies
        return ml_scale, scale, copies, price

    def _pick_files(self):
        if self.is_busy:
            return
        paths = filedialog.askopenfilenames(
            title=self.t("add_pdfs"),
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        if paths:
            self._start_analysis([Path(p) for p in paths])

    def _pick_folder(self):
        if self.is_busy:
            return
        folder = filedialog.askdirectory(title=self.t("scan_folder"))
        if not folder:
            return
        pdfs = sorted(Path(folder).glob("*.pdf"))
        if not pdfs:
            messagebox.showinfo(self.t("ok"), self.t("no_pdf"))
            return
        self._start_analysis(pdfs)

    def _start_analysis(self, paths: list[Path]):
        self.is_busy = True
        self.btn_add_files.config(state="disabled")
        self.btn_scan_folder.config(state="disabled")
        self.progress["value"] = 0

        dpi = self._get_int(self.dpi_var, 150, 36)
        ml_per_m2 = self._get_float(self.ml_var, 10.0, 0.1)
        self.base_ml_per_m2 = ml_per_m2

        def worker():
            out: list[FileInkResult] = []
            total = len(paths)
            for idx, p in enumerate(paths, start=1):
                self.after(0, lambda i=idx, t=total, n=p.name: self._update_progress(i, t, n))
                out.append(analyze_pdf_file(p, dpi=dpi, ml_per_m2=ml_per_m2))
            self.after(0, lambda: self._finish_analysis(out))

        threading.Thread(target=worker, daemon=True).start()

    def _update_progress(self, idx: int, total: int, name: str):
        self.progress["value"] = (idx / total) * 100
        self.lbl_status.config(text=f"{self.t('analyzing')} ({idx}/{total}): {name[:22]}")

    def _finish_analysis(self, new_results: list[FileInkResult]):
        self.results.extend(new_results)
        self.is_busy = False
        self.btn_add_files.config(state="normal")
        self.btn_scan_folder.config(state="normal")
        self.progress["value"] = 100
        self.lbl_status.config(text=f"{self.t('done')} (+{len(new_results)})")
        self._render_table()
        self._refresh_totals()

    def _render_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        ml_scale, scale, copies, price = self._scale_factor()
        is_rtl = self.lang == "ar"

        for idx, res in enumerate(self.results):
            if res.error:
                vals = (res.filename, "ERR", "-", "-", "-", "-", "-", "-", "-", res.error[:30])
                tag = "warn"
            else:
                c_ml = res.c_ml * scale
                m_ml = res.m_ml * scale
                y_ml = res.y_ml * scale
                k_ml = res.k_ml * scale
                tot_ml = c_ml + m_ml + y_ml + k_ml
                cost = res.total_ml * scale * price
                vals = (
                    res.filename,
                    res.page_count * copies,
                    f"{res.total_area_m2 * copies:.3f}",
                    f"{c_ml:.2f}",
                    f"{m_ml:.2f}",
                    f"{y_ml:.2f}",
                    f"{k_ml:.2f}",
                    f"{tot_ml:.2f}",
                    f"{cost:,.2f}",
                    f"{res.max_tac_pct:.1f}%",
                )
                tag = "warn" if res.max_tac_pct > 300 else "ok"

            if is_rtl:
                vals = tuple(reversed(vals))
            self.tree.insert("", "end", iid=str(idx), values=vals, tags=(tag,))

    def _refresh_totals(self):
        ml_scale, scale, copies, price = self._scale_factor()
        valid = [r for r in self.results if not r.error]
        tot_pages = sum(r.page_count * copies for r in valid)
        tot_area = sum(r.total_area_m2 * copies for r in valid)
        tot_c = sum(r.c_ml * scale for r in valid)
        tot_m = sum(r.m_ml * scale for r in valid)
        tot_y = sum(r.y_ml * scale for r in valid)
        tot_k = sum(r.k_ml * scale for r in valid)
        tot_ink = tot_c + tot_m + tot_y + tot_k
        tot_cost = tot_ink * price

        self.lbl_kpi_files.config(text=f"{len(valid)} PDF  •  {tot_pages} p.")
        self.lbl_kpi_files_sub.config(text=f"{tot_area:.3f} m²   (×{copies})")

        self.lbl_kpi_ink.config(text=f"{tot_ink:.2f} mL")
        self.lbl_kpi_ink_sub.config(text=f"C:{tot_c:.1f}  M:{tot_m:.1f}  Y:{tot_y:.1f}  K:{tot_k:.1f}")

        self.lbl_kpi_cost.config(text=f"{tot_cost:,.2f}")
        per_book = (tot_cost / len(valid)) if valid else 0.0
        self.lbl_kpi_cost_sub.config(text=f"Avg/PDF: {per_book:,.2f}")

    def _remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        indices = sorted((int(i) for i in sel), reverse=True)
        for idx in indices:
            if 0 <= idx < len(self.results):
                self.results.pop(idx)
        self._render_table()
        self._refresh_totals()

    def _clear_all(self):
        self.results.clear()
        self.progress["value"] = 0
        self.lbl_status.config(text=self.t("ready"))
        self._render_table()
        self._refresh_totals()

    def _on_double_click(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.results):
            res = self.results[idx]
            if not res.error:
                self._show_page_details(res)

    def _show_page_details(self, res: FileInkResult):
        ml_scale, _, _, price = self._scale_factor()
        win = tk.Toplevel(self)
        win.title(f"{self.t('pages_win')} — {res.filename}")
        win.geometry("760x440")
        win.configure(bg=BG_APP)

        wrap = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        cols = ("page", "size", "c", "m", "y", "k", "total", "cost", "tac")
        tree = ttk.Treeview(wrap, columns=cols, show="headings", style="Modern.Treeview")
        for c, w in [("page", 60), ("size", 110), ("c", 70), ("m", 70), ("y", 70), ("k", 70), ("total", 85), ("cost", 80), ("tac", 80)]:
            tree.heading(c, text=c.upper())
            tree.column(c, width=w, anchor="center")

        for p in res.pages:
            p_tot = p.total_ml * ml_scale
            tree.insert(
                "",
                "end",
                values=(
                    p.page_number,
                    f"{p.width_cm}×{p.height_cm} cm",
                    f"{p.c_ml * ml_scale:.3f}",
                    f"{p.m_ml * ml_scale:.3f}",
                    f"{p.y_ml * ml_scale:.3f}",
                    f"{p.k_ml * ml_scale:.3f}",
                    f"{p_tot:.3f}",
                    f"{p_tot * price:,.2f}",
                    f"{p.tac_pct}%",
                ),
            )

        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview, style="Modern.Vertical.TScrollbar")
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _send_selected_to_stock(self):
        if self.on_send_to_stock is None:
            return
        sel = self.tree.selection()
        if not sel:
            if len(self.results) == 1 and not self.results[0].error:
                idx = 0
            else:
                messagebox.showwarning(self.t("err"), self.t("select_one"))
                return
        else:
            idx = int(sel[0])

        res = self.results[idx]
        if res.error:
            return
        ml_scale, _, copies, price = self._scale_factor()
        unit_cost = round(res.total_ml * ml_scale * price, 2)
        self.on_send_to_stock(res.filename, copies, unit_cost)

    def _export_csv(self):
        valid = [r for r in self.results if not r.error]
        if not valid:
            messagebox.showinfo(self.t("ok"), self.t("no_data"))
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        _, scale, copies, price = self._scale_factor()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Fichier", "Pages", "Surface (m2)", "C (mL)", "M (mL)", "Y (mL)", "K (mL)", "Total (mL)", "Cout", "TAC Max %"])
            for r in valid:
                tot = r.total_ml * scale
                w.writerow([
                    r.filename,
                    r.page_count * copies,
                    round(r.total_area_m2 * copies, 4),
                    round(r.c_ml * scale, 2),
                    round(r.m_ml * scale, 2),
                    round(r.y_ml * scale, 2),
                    round(r.k_ml * scale, 2),
                    round(tot, 2),
                    round(tot * price, 2),
                    r.max_tac_pct,
                ])
        messagebox.showinfo(self.t("ok"), self.t("export_ok"))

    def _export_excel(self):
        valid = [r for r in self.results if not r.error]
        if not valid:
            messagebox.showinfo(self.t("ok"), self.t("no_data"))
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        _, scale, copies, price = self._scale_factor()
        wb = Workbook()
        ws = wb.active
        ws.title = "CMJN Ink Report"
        headers = ["Fichier", "Pages", "Surface (m²)", "C (mL)", "M (mL)", "Y (mL)", "K (mL)", "Total (mL)", "Coût", "TAC Max (%)"]
        ws.append(headers)
        fill = PatternFill("solid", fgColor="1E293B")
        font = Font(bold=True, color="FFFFFF")
        for cell in ws[1]:
            cell.fill = fill
            cell.font = font
            cell.alignment = Alignment(horizontal="center")
        for r in valid:
            tot = r.total_ml * scale
            ws.append([
                r.filename,
                r.page_count * copies,
                round(r.total_area_m2 * copies, 4),
                round(r.c_ml * scale, 2),
                round(r.m_ml * scale, 2),
                round(r.y_ml * scale, 2),
                round(r.k_ml * scale, 2),
                round(tot, 2),
                round(tot * price, 2),
                r.max_tac_pct,
            ])
        wb.save(path)
        messagebox.showinfo(self.t("ok"), self.t("export_ok"))
