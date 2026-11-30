import csv
import ctypes
import hashlib
import os
import platform
import shutil
import sqlite3
import sys
import uuid
from datetime import date, datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from credits_tab import CreditsFrame
from pdf_ink_tab import PdfInkFrame


def get_data_dir() -> Path:
    if getattr(sys, "frozen", False):
        sys_name = platform.system()
        if sys_name == "Windows":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        elif sys_name == "Darwin":
            base = Path.home() / "Library" / "Application Support"
        else:
            base = Path.home() / ".local" / "share"
        data_dir = base / "SmartSpeedManager"
    else:
        data_dir = Path(__file__).resolve().parent
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


DB_NAME = get_data_dir() / "recette_stock.db"
APP_NAME = "Smart Speed Manager (SSM)"
APP_VERSION = "1.2.2"
APP_SECRET = "DzStock#2026!K9mP4xQ8@Prv"
DEFAULT_PIN = "1234"
DEFAULT_LANG = "fr"

BG_APP = "#f4f6f9"
BG_CARD = "#ffffff"
BG_SIDEBAR = "#ffffff"
BG_INPUT = "#ffffff"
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
COLOR_WARN_BG = "#fef3c7"
FONT_FAMILY = "Helvetica Neue" if platform.system() == "Darwin" else "Segoe UI"


class FlatButton(tk.Label):
    """Cross-platform button using tk.Label so bg/fg colors render properly on macOS and Windows."""

    def __init__(self, master=None, command=None, activebackground=None, activeforeground=None, relief=None, **kwargs):
        self._command = command
        self._active_bg = activebackground
        self._active_fg = activeforeground
        kwargs.setdefault("cursor", "hand2")
        super().__init__(master, **kwargs)
        self.bind("<Button-1>", self._on_click)

    def _on_click(self, event=None):
        if self._command is not None:
            self._command()

    def configure(self, cnf=None, **kwargs):
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        if "activebackground" in kwargs:
            self._active_bg = kwargs.pop("activebackground")
        if "activeforeground" in kwargs:
            self._active_fg = kwargs.pop("activeforeground")
        kwargs.pop("relief", None)
        return super().configure(cnf, **kwargs)

    config = configure

TRANSLATIONS = {
    "app_title": {"fr": "Smart Speed Manager (SSM) - Gestion Achats, Ventes & Recettes", "ar": "Smart Speed Manager (SSM) - إدارة المشتريات والمبيعات والروسات"},
    "tab_stock": {"fr": "Stock & Recettes", "ar": "المخزون والروسات"},
    "tab_credits": {"fr": "Crédits Clients & Fournisseurs", "ar": "ديون الزبائن والموردين"},
    "tab_pdf": {"fr": "PDF Master CMJN (mL)", "ar": "حاسبة حبر PDF"},
    "sb_sub": {"fr": "Suivi achats & ventes", "ar": "متابعة المشتريات والمبيعات"},
    "new_op_btn": {"fr": "+ Nouvelle opération", "ar": "+ عملية جديدة"},
    "stock_btn": {"fr": "État du stock", "ar": "جرد المخزون"},
    "export_btn": {"fr": "Exporter CSV", "ar": "تصدير CSV"},
    "backup_btn": {"fr": "Sauvegarde DB", "ar": "نسخ احتياطي"},
    "period_title": {"fr": "Période d'affichage", "ar": "عرض الفترة"},
    "p_today": {"fr": "Aujourd'hui", "ar": "اليوم"},
    "p_today_sub": {"fr": "Opérations du jour", "ar": "عمليات اليوم الحالي"},
    "p_month": {"fr": "Ce mois", "ar": "هذا الشهر"},
    "p_month_sub": {"fr": "Opérations du mois", "ar": "كل عمليات الشهر"},
    "p_all": {"fr": "Tout", "ar": "الكل"},
    "p_all_sub": {"fr": "Tous les enregistrements", "ar": "جميع السجلات"},
    "p_custom": {"fr": "Personnalisé", "ar": "فترة مخصصة"},
    "p_custom_sub": {"fr": "Plage de dates", "ar": "تحديد من - إلى"},
    "today_lbl": {"fr": "Aujourd'hui", "ar": "تاريخ اليوم"},
    "lang_toggle": {"fr": "العربية", "ar": "Français"},
    "dash_title": {"fr": "Tableau de bord Achats & Ventes", "ar": "لوحة متابعة المشتريات والمبيعات"},
    "kpi_today": {"fr": "RECETTE DU JOUR", "ar": "روسات اليوم"},
    "kpi_month": {"fr": "RECETTE DU MOIS", "ar": "روسات الشهر"},
    "kpi_all": {"fr": "RECETTE TOTALE", "ar": "إجمالي الروسات (الكل)"},
    "buys_today": {"fr": "ACHATS DU JOUR", "ar": "مشتريات اليوم"},
    "buys_month": {"fr": "ACHATS DU MOIS", "ar": "مشتريات الشهر"},
    "buys_all": {"fr": "ACHATS TOTAL", "ar": "إجمالي المشتريات"},
    "sales_today": {"fr": "VENTES DU JOUR", "ar": "مبيعات اليوم"},
    "sales_month": {"fr": "VENTES DU MOIS", "ar": "مبيعات الشهر"},
    "sales_all": {"fr": "VENTES TOTAL", "ar": "إجمالي المبيعات"},
    "sales_short": {"fr": "Ventes", "ar": "مبيعات"},
    "buys_short": {"fr": "Achats", "ar": "مشتريات"},
    "profit_section": {"fr": "Bénéfice net (Ventes - Achats)", "ar": "الفائدة الصافية (المبيعات - المشتريات)"},
    "show_profit": {"fr": "🔒 Afficher bénéfice", "ar": "🔒 إظهار الفائدة"},
    "hide_profit": {"fr": "👁 Masquer bénéfice", "ar": "👁 إخفاء الفائدة"},
    "change_pin": {"fr": "Changer PIN", "ar": "تغيير الكود"},
    "prof_today": {"fr": "Bénéfice Jour", "ar": "فائدة اليوم"},
    "prof_month": {"fr": "Bénéfice Mois", "ar": "فائدة الشهر"},
    "prof_all": {"fr": "Bénéfice Total", "ar": "فائدة الكل"},
    "form_new": {"fr": "Nouvelle opération", "ar": "إضافة عملية جديدة"},
    "form_edit": {"fr": "Modifier l'opération #", "ar": "تعديل العملية #"},
    "sale_type": {"fr": "Vente (Sortie)", "ar": "مبيعات (Sortie)"},
    "buy_type": {"fr": "Achat (Entrée)", "ar": "مشتريات (Entrée)"},
    "save_btn": {"fr": "+ Enregistrer", "ar": "+ حفظ العملية"},
    "update_btn": {"fr": "Mettre à jour", "ar": "تحديث العملية"},
    "cancel_btn": {"fr": "Annuler", "ar": "إلغاء"},
    "item_lbl": {"fr": "Produit / Désignation", "ar": "المنتج / البيان"},
    "client_lbl": {"fr": "Client", "ar": "الزبون"},
    "date_lbl": {"fr": "Date", "ar": "التاريخ"},
    "qty_lbl": {"fr": "Qté", "ar": "الكمية"},
    "price_lbl": {"fr": "Prix unitaire", "ar": "سعر الوحدة"},
    "total_lbl": {"fr": "Total", "ar": "الإجمالي"},
    "search_lbl": {"fr": "Recherche :", "ar": "بحث:"},
    "f_all": {"fr": "Tout", "ar": "الكل"},
    "f_sales": {"fr": "Ventes", "ar": "مبيعات"},
    "f_buys": {"fr": "Achats", "ar": "مشتريات"},
    "from_lbl": {"fr": "Du :", "ar": "من:"},
    "to_lbl": {"fr": "Au :", "ar": "إلى:"},
    "apply_btn": {"fr": "Appliquer", "ar": "تطبيق"},
    "del_btn": {"fr": "Supprimer", "ar": "حذف المحدد"},
    "col_type": {"fr": "Type", "ar": "النوع"},
    "status_ops": {"fr": "Opérations", "ar": "العمليات"},
    "status_net": {"fr": "Net affiché", "ar": "الصافي المعروض"},
    "err": {"fr": "Erreur", "ar": "خطأ"},
    "warn": {"fr": "Attention", "ar": "تنبيه"},
    "confirm": {"fr": "Confirmation", "ar": "تأكيد"},
    "done": {"fr": "Succès", "ar": "تم"},
    "err_date": {"fr": "Format de date requis : YYYY-MM-DD", "ar": "صيغة التاريخ يجب أن تكون YYYY-MM-DD"},
    "err_item": {"fr": "Veuillez saisir le nom du produit", "ar": "يرجى إدخال اسم المنتج أو البيان"},
    "err_nums": {"fr": "Veuillez saisir une quantité et un prix valides", "ar": "يرجى إدخال كمية وسعر صحيحين"},
    "warn_del": {"fr": "Sélectionnez au moins une ligne à supprimer", "ar": "اختر صفاً واحداً على الأقل للحذف"},
    "confirm_del_1": {"fr": "Voulez-vous supprimer cette opération ?", "ar": "هل تريد حذف هذه العملية؟"},
    "confirm_del_n": {"fr": "Supprimer les {n} opérations sélectionnées ?", "ar": "هل تريد حذف {n} عمليات محددة؟"},
    "pin_title": {"fr": "Code PIN", "ar": "الكود السري"},
    "pin_prompt": {"fr": "Entrez le code PIN pour afficher le bénéfice :", "ar": "أدخل الكود السري لإظهار الفائدة:"},
    "pin_del_prompt": {"fr": "Entrez le code PIN pour supprimer :", "ar": "أدخل الكود السري لتأكيد الحذف:"},
    "pin_wrong": {"fr": "Code PIN incorrect", "ar": "الكود السري غير صحيح"},
    "pin_change_title": {"fr": "Changer le code PIN", "ar": "تغيير الكود"},
    "pin_old": {"fr": "Entrez le code PIN actuel :", "ar": "أدخل الكود السري الحالي:"},
    "pin_old_wrong": {"fr": "Code PIN actuel incorrect", "ar": "الكود الحالي غير صحيح"},
    "pin_new": {"fr": "Entrez le nouveau code PIN :", "ar": "أدخل الكود السري الجديد:"},
    "pin_confirm": {"fr": "Confirmez le nouveau code PIN :", "ar": "أعد إدخال الكود الجديد للتأكيد:"},
    "pin_mismatch": {"fr": "Les deux codes ne correspondent pas", "ar": "الكودان غير متطابقين"},
    "pin_saved": {"fr": "Code PIN modifié avec succès", "ar": "تم تغيير الكود السري بنجاح"},
    "stock_win_title": {"fr": "État du stock actuel", "ar": "جرد المخزون الحالي"},
    "stock_win_hdr": {"fr": "Résumé du stock par produit (Entrées - Sorties)", "ar": "ملخص المخزون حسب المنتج (الداخل - الخارج)"},
    "stock_in": {"fr": "Entrées (Qté)", "ar": "المشتريات (كمية)"},
    "stock_out": {"fr": "Sorties (Qté)", "ar": "المبيعات (كمية)"},
    "stock_rem": {"fr": "Stock restant", "ar": "الرصيد المتبقي"},
    "export_title": {"fr": "Exporter les opérations en CSV", "ar": "تصدير العمليات إلى CSV"},
    "export_ok": {"fr": "Données exportées avec succès", "ar": "تم تصدير البيانات بنجاح"},
    "backup_title": {"fr": "Enregistrer une sauvegarde", "ar": "حفظ نسخة احتياطية"},
    "backup_ok": {"fr": "Sauvegarde enregistrée avec succès", "ar": "تم حفظ النسخة الاحتياطية بنجاح"},
    "about_btn": {"fr": "À propos", "ar": "حول التطبيق"},
    "about_title": {"fr": "À propos - Smart Speed Manager (SSM)", "ar": "حول التطبيق - Smart Speed Manager (SSM)"},
    "about_ver": {"fr": f"Version {APP_VERSION}", "ar": f"الإصدار {APP_VERSION}"},
    "about_desc": {
        "fr": "Application de gestion des achats, ventes, recettes et suivi du stock.",
        "ar": "تطبيق متكامل لإدارة المشتريات والمبيعات والروسات ومتابعة المخزون.",
    },
    "about_org": {"fr": "ISC - Intelligent Solution Center", "ar": "ISC - Intelligent Solution Center"},
    "about_sup": {"fr": "Sous la supervision de l'ingénieur :\nMohamed Amine Medjouri", "ar": "تحت إشراف المهندس:\nمحمد أمين مجوري"},
    "about_phone": {"fr": "Téléphone : 0660652607", "ar": "الهاتف: 0660652607"},
    "close_btn": {"fr": "Fermer", "ar": "إغلاق"},
}


def enable_high_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def get_machine_id() -> str:
    raw = f"{uuid.getnode()}-{platform.node()}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest().upper()
    return f"SR-{digest[:4]}-{digest[4:8]}"


def expected_activation_code(machine_id: str) -> str:
    raw = f"{APP_SECRET}:{machine_id}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest().upper()
    return f"{digest[:4]}-{digest[4:8]}-{digest[8:12]}"


def is_activated() -> bool:
    machine_id = get_machine_id()
    with sqlite3.connect(DB_NAME) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'license_key'").fetchone()
    if not row:
        return False
    return row[0].strip().upper() == expected_activation_code(machine_id)


def save_license(code: str):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('license_key', ?)", (code.strip().upper(),))
        conn.commit()


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                op_date TEXT NOT NULL,
                op_type TEXT NOT NULL CHECK(op_type IN ('entree', 'sortie')),
                client_name TEXT DEFAULT '',
                item_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit_price REAL NOT NULL,
                total REAL NOT NULL
            )
            """
        )
        cols = [r[1] for r in conn.execute("PRAGMA table_info(operations)").fetchall()]
        if "client_name" not in cols:
            conn.execute("ALTER TABLE operations ADD COLUMN client_name TEXT DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_operations_date_type ON operations(op_date, op_type)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('profit_pin_hash', ?)",
            (hash_pin(DEFAULT_PIN),),
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('language', ?)",
            (DEFAULT_LANG,),
        )
        conn.commit()


class ActivationWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.activated = False
        self.machine_id = get_machine_id()

        self.title("Activation du logiciel")
        self.geometry("460x320")
        self.resizable(False, False)
        self.configure(bg=BG_APP)

        card = tk.Frame(self, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=24, pady=22)
        card.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(card, text="Activation requise", bg=BG_CARD, fg=NAVY_DARK, font=("Segoe UI", 14, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            card,
            text="Communiquez cet identifiant pour obtenir votre code d'activation :",
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(4, 12))

        id_row = tk.Frame(card, bg=BLUE_SOFT, highlightbackground=BLUE_BORDER, highlightthickness=1, padx=10, pady=8)
        id_row.pack(fill="x", pady=(0, 14))

        tk.Label(id_row, text=self.machine_id, bg=BLUE_SOFT, fg=NAVY_DARK, font=("Segoe UI", 11, "bold")).pack(
            side="left"
        )
        FlatButton(
            id_row,
            text="Copier",
            command=self._copy_id,
            bg=BG_CARD,
            fg=NAVY_DARK,
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=10,
            pady=2,
            cursor="hand2",
        ).pack(side="right")

        tk.Label(card, text="Code d'activation :", bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(
            anchor="w", pady=(0, 4)
        )
        self.entry_code = tk.Entry(
            card,
            font=("Segoe UI", 11, "bold"),
            justify="center",
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INPUT_BORDER,
            highlightcolor=NAVY_DARK,
        )
        self.entry_code.pack(fill="x", ipady=6, pady=(0, 16))
        self.entry_code.bind("<Return>", lambda e: self._activate())
        self.entry_code.focus_set()

        FlatButton(
            card,
            text="Activer maintenant",
            command=self._activate,
            bg=NAVY_DARK,
            fg="white",
            activebackground=NAVY_HOVER,
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            pady=8,
            cursor="hand2",
        ).pack(fill="x")

    def _copy_id(self):
        self.clipboard_clear()
        self.clipboard_append(self.machine_id)
        messagebox.showinfo("Copié", "ID Machine copié dans le presse-papiers.")

    def _activate(self):
        code = self.entry_code.get().strip().upper()
        if code == expected_activation_code(self.machine_id):
            save_license(code)
            self.activated = True
            messagebox.showinfo("Succès", "Logiciel activé avec succès !")
            self.destroy()
        else:
            messagebox.showerror("Erreur", "Code d'activation invalide.")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.lang = self._load_language()
        self.title(self.t("app_title"))
        self.geometry("1240x820")
        self.minsize(1040, 700)
        self.configure(bg=BG_APP)

        self.filter_period = tk.StringVar(value="today")
        self.filter_type = tk.StringVar(value="all")
        self.op_type_var = tk.StringVar(value="sortie")
        self.search_var = tk.StringVar()

        self.editing_id = None
        self.all_items = []
        self.sort_col = None
        self.sort_reverse = False
        self.profit_visible = False
        self.profit_values = (0.0, 0.0, 0.0)

        self.shell = None
        self.nav_bar = None
        self.tab_container = None
        self.credits_tab = None
        self.pdf_tab = None
        self.active_tab = "stock"
        self.period_cards = {}
        self.type_buttons = {}

        self._setup_styles()
        self._build_nav_and_tabs()
        self._build_ui()
        self.refresh_data()

    def t(self, key: str) -> str:
        return TRANSLATIONS[key][self.lang]

    def _load_language(self) -> str:
        with sqlite3.connect(DB_NAME) as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = 'language'").fetchone()
        return row[0] if row and row[0] in ("fr", "ar") else DEFAULT_LANG

    def toggle_language(self):
        self.lang = "ar" if self.lang == "fr" else "fr"
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('language', ?)", (self.lang,))
            conn.commit()
        self.title(self.t("app_title"))
        self._update_nav_bar()
        self._build_ui()
        self.refresh_data()
        if self.credits_tab is not None:
            self.credits_tab.set_language(self.lang)
        if self.pdf_tab is not None:
            self.pdf_tab.set_language(self.lang)
        self._switch_tab(self.active_tab)

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            "Modern.Treeview",
            background=BG_CARD,
            foreground=TEXT_MAIN,
            fieldbackground=BG_CARD,
            rowheight=36,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure(
            "Modern.Treeview.Heading",
            background="#f8fafc",
            foreground=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(10, 9),
        )
        style.map("Modern.Treeview.Heading", background=[("active", "#f1f5f9")])
        style.map(
            "Modern.Treeview",
            background=[("selected", BLUE_SOFT)],
            foreground=[("selected", TEXT_MAIN)],
        )

        style.configure(
            "Modern.TCombobox",
            fieldbackground=BG_INPUT,
            background="#f8fafc",
            foreground=TEXT_MAIN,
            bordercolor=INPUT_BORDER,
            lightcolor=INPUT_BORDER,
            darkcolor=INPUT_BORDER,
            arrowcolor=TEXT_MUTED,
            padding=5,
        )
        style.map(
            "Modern.TCombobox",
            fieldbackground=[("readonly", BG_INPUT), ("focus", "#ffffff")],
            bordercolor=[("focus", NAVY_DARK)],
        )

        style.configure(
            "Modern.Vertical.TScrollbar",
            gripcount=0,
            background="#cbd5e1",
            darkcolor="#cbd5e1",
            lightcolor="#cbd5e1",
            troughcolor="#f8fafc",
            bordercolor="#f8fafc",
            arrowcolor=TEXT_MUTED,
            width=9,
        )

    def _add_hover(self, widget, normal_bg, hover_bg):
        widget.bind("<Enter>", lambda e: widget.config(bg=hover_bg))
        widget.bind("<Leave>", lambda e: widget.config(bg=normal_bg))

    def _styled_entry(self, parent, width=16, justify="center", textvariable=None):
        return tk.Entry(
            parent,
            font=("Segoe UI", 10),
            width=width,
            justify=justify,
            textvariable=textvariable,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INPUT_BORDER,
            highlightcolor=NAVY_DARK,
            insertbackground=TEXT_MAIN,
        )

    def _build_nav_and_tabs(self):
        self.nav_bar = tk.Frame(self, bg=NAVY_DARK, padx=16, pady=8)
        self.nav_bar.pack(fill="x")

        self.btn_tab_stock = FlatButton(
            self.nav_bar,
            text=self.t("tab_stock"),
            command=lambda: self._switch_tab("stock"),
            font=(FONT_FAMILY, 10, "bold"),
            padx=16,
            pady=6,
        )
        self.btn_tab_stock.pack(side="left", padx=(0, 8))

        self.btn_tab_credits = FlatButton(
            self.nav_bar,
            text=self.t("tab_credits"),
            command=lambda: self._switch_tab("credits"),
            font=(FONT_FAMILY, 10, "bold"),
            padx=16,
            pady=6,
        )
        self.btn_tab_credits.pack(side="left", padx=(0, 8))

        self.btn_tab_pdf = FlatButton(
            self.nav_bar,
            text=self.t("tab_pdf"),
            command=lambda: self._switch_tab("pdf"),
            font=(FONT_FAMILY, 10, "bold"),
            padx=16,
            pady=6,
        )
        self.btn_tab_pdf.pack(side="left")

        tk.Label(
            self.nav_bar,
            text=f"{APP_NAME}  •  v{APP_VERSION}",
            bg=NAVY_DARK,
            fg="#94a3b8",
            font=(FONT_FAMILY, 9, "bold"),
        ).pack(side="right")

        self.tab_container = tk.Frame(self, bg=BG_APP)
        self.tab_container.pack(fill="both", expand=True)

        self.credits_tab = CreditsFrame(
            self.tab_container,
            db_path=DB_NAME,
            lang=self.lang,
            verify_pin_cb=self._prompt_and_verify_del_pin,
            on_sync=self.refresh_data,
        )
        self.pdf_tab = PdfInkFrame(self.tab_container, lang=self.lang, on_send_to_stock=self._receive_from_pdf)
        self._update_nav_bar()

    def _prompt_and_verify_del_pin(self) -> bool:
        pin = simpledialog.askstring(self.t("pin_title"), self.t("pin_del_prompt"), show="*", parent=self)
        if pin is None:
            return False
        if not self._verify_pin(pin):
            messagebox.showerror(self.t("err"), self.t("pin_wrong"))
            return False
        return True

    def _update_nav_bar(self):
        self.btn_tab_stock.config(text=self.t("tab_stock"))
        self.btn_tab_credits.config(text=self.t("tab_credits"))
        self.btn_tab_pdf.config(text=self.t("tab_pdf"))
        for name, btn in [
            ("stock", self.btn_tab_stock),
            ("credits", self.btn_tab_credits),
            ("pdf", self.btn_tab_pdf),
        ]:
            if self.active_tab == name:
                btn.config(bg=COLOR_PRIMARY, fg="white")
            else:
                btn.config(bg=NAVY_HOVER, fg="#cbd5e1")

    def _switch_tab(self, tab_name: str):
        self.active_tab = tab_name
        if self.shell is not None:
            self.shell.pack_forget()
        if self.credits_tab is not None:
            self.credits_tab.pack_forget()
        if self.pdf_tab is not None:
            self.pdf_tab.pack_forget()

        if tab_name == "credits" and self.credits_tab is not None:
            self.credits_tab.refresh_data()
            self.credits_tab.pack(fill="both", expand=True)
        elif tab_name == "pdf" and self.pdf_tab is not None:
            self.pdf_tab.pack(fill="both", expand=True)
        elif self.shell is not None:
            self.refresh_data()
            self.shell.pack(fill="both", expand=True)
        self._update_nav_bar()

    def _receive_from_pdf(self, item_name: str, qty: int, unit_price: float):
        self._switch_tab("stock")
        self._reset_form()
        self._set_op_type("sortie")
        self.entry_item.set(item_name)
        self.entry_qty.delete(0, tk.END)
        self.entry_qty.insert(0, str(qty))
        self.entry_price.delete(0, tk.END)
        self.entry_price.insert(0, f"{unit_price:.2f}")
        self._update_preview()

    def _build_ui(self):
        if self.shell is not None:
            self.shell.destroy()

        self.period_cards = {}
        self.type_buttons = {}

        is_rtl = self.lang == "ar"
        sb_side = "right" if is_rtl else "left"
        main_side = "left" if is_rtl else "right"
        anchor_dir = "e" if is_rtl else "w"
        flow_start = "right" if is_rtl else "left"
        flow_end = "left" if is_rtl else "right"
        entry_justify = "right" if is_rtl else "left"

        self.shell = tk.Frame(self.tab_container, bg=BG_APP)
        if self.active_tab == "stock":
            self.shell.pack(fill="both", expand=True)

        # Barre latérale
        sidebar = tk.Frame(
            self.shell,
            bg=BG_SIDEBAR,
            width=250,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        sidebar.pack(side=sb_side, fill="y")
        sidebar.pack_propagate(False)

        sb_inner = tk.Frame(sidebar, bg=BG_SIDEBAR, padx=16, pady=18)
        sb_inner.pack(fill="both", expand=True)

        tk.Label(
            sb_inner,
            text="Smart Speed Manager",
            bg=BG_SIDEBAR,
            fg=TEXT_MAIN,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor=anchor_dir)
        tk.Label(
            sb_inner,
            text=self.t("sb_sub"),
            bg=BG_SIDEBAR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor=anchor_dir, pady=(0, 16))

        btn_new = FlatButton(
            sb_inner,
            text=self.t("new_op_btn"),
            command=self.cancel_edit,
            bg=NAVY_DARK,
            fg="white",
            activebackground=NAVY_HOVER,
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            pady=9,
            cursor="hand2",
        )
        btn_new.pack(fill="x", pady=(0, 8))
        self._add_hover(btn_new, NAVY_DARK, NAVY_HOVER)

        for key, cmd in [
            ("stock_btn", self.open_stock_window),
            ("export_btn", self.export_csv),
            ("backup_btn", self.backup_db),
        ]:
            b = FlatButton(
                sb_inner,
                text=self.t(key),
                command=cmd,
                bg=BG_CARD,
                fg=TEXT_MAIN,
                activebackground="#f8fafc",
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                highlightthickness=1,
                highlightbackground=BORDER_COLOR,
                pady=7,
                cursor="hand2",
            )
            b.pack(fill="x", pady=(0, 8))
            self._add_hover(b, BG_CARD, "#f8fafc")

        tk.Frame(sb_inner, bg=BORDER_COLOR, height=1).pack(fill="x", pady=12)

        tk.Label(
            sb_inner,
            text=self.t("period_title"),
            bg=BG_SIDEBAR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor=anchor_dir, pady=(0, 8))

        for t_key, s_key, val in [
            ("p_today", "p_today_sub", "today"),
            ("p_month", "p_month_sub", "month"),
            ("p_all", "p_all_sub", "all"),
            ("p_custom", "p_custom_sub", "custom"),
        ]:
            card = tk.Frame(
                sb_inner,
                bg=BG_CARD,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1,
                padx=12,
                pady=8,
                cursor="hand2",
            )
            card.pack(fill="x", pady=(0, 6))
            lbl_t = tk.Label(card, text=self.t(t_key), bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 10, "bold"))
            lbl_t.pack(anchor=anchor_dir)
            lbl_s = tk.Label(card, text=self.t(s_key), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8))
            lbl_s.pack(anchor=anchor_dir)

            for w in (card, lbl_t, lbl_s):
                w.bind("<Button-1>", lambda e, v=val: self._set_period_filter(v))
            self.period_cards[val] = (card, lbl_t, lbl_s)

        bottom_sb = tk.Frame(sb_inner, bg=BG_SIDEBAR)
        bottom_sb.pack(side="bottom", fill="x")

        btn_about = FlatButton(
            bottom_sb,
            text=f"ℹ  {self.t('about_btn')}",
            command=self.open_about_window,
            bg="#f8fafc",
            fg=NAVY_DARK,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            pady=6,
            cursor="hand2",
        )
        btn_about.pack(fill="x", pady=(0, 8))
        self._add_hover(btn_about, "#f8fafc", "#f1f5f9")

        btn_lang = FlatButton(
            bottom_sb,
            text=f"🌐  {self.t('lang_toggle')}",
            command=self.toggle_language,
            bg="#f8fafc",
            fg=NAVY_DARK,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            pady=6,
            cursor="hand2",
        )
        btn_lang.pack(fill="x", pady=(0, 8))
        self._add_hover(btn_lang, "#f8fafc", "#f1f5f9")

        self.lbl_today_header = tk.Label(
            bottom_sb,
            text=f"{self.t('today_lbl')}: {date.today().isoformat()}",
            bg="#f8fafc",
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            pady=6,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        self.lbl_today_header.pack(fill="x")

        # Contenu principal
        main = tk.Frame(self.shell, bg=BG_APP, padx=22, pady=16)
        main.pack(side=main_side, fill="both", expand=True)

        top_bar = tk.Frame(main, bg=BG_APP)
        top_bar.pack(fill="x", pady=(0, 12))

        tk.Label(
            top_bar,
            text=self.t("dash_title"),
            bg=BG_APP,
            fg=TEXT_MAIN,
            font=("Segoe UI", 16, "bold"),
        ).pack(side=flow_start)

        self.lbl_status_top = tk.Label(
            top_bar,
            text="",
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        self.lbl_status_top.pack(side=flow_end)

        cards_row = tk.Frame(main, bg=BG_APP)
        cards_row.pack(fill="x", pady=(0, 8))

        if is_rtl:
            self.card_all = self._create_kpi_card(cards_row, self.t("kpi_all"), 0, dark=True, anchor_dir=anchor_dir)
            self.card_month = self._create_kpi_card(cards_row, self.t("kpi_month"), 1, dark=False, anchor_dir=anchor_dir)
            self.card_today = self._create_kpi_card(cards_row, self.t("kpi_today"), 2, dark=False, anchor_dir=anchor_dir)
        else:
            self.card_today = self._create_kpi_card(cards_row, self.t("kpi_today"), 0, dark=False, anchor_dir=anchor_dir)
            self.card_month = self._create_kpi_card(cards_row, self.t("kpi_month"), 1, dark=False, anchor_dir=anchor_dir)
            self.card_all = self._create_kpi_card(cards_row, self.t("kpi_all"), 2, dark=True, anchor_dir=anchor_dir)

        for c in range(3):
            cards_row.columnconfigure(c, weight=1)

        buys_row = tk.Frame(main, bg=BG_APP)
        buys_row.pack(fill="x", pady=(0, 6))

        if is_rtl:
            self.lbl_buy_all = self._create_stat_card(
                buys_row, self.t("buys_all"), 0, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=True
            )
            self.lbl_buy_month = self._create_stat_card(
                buys_row, self.t("buys_month"), 1, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=False
            )
            self.lbl_buy_today = self._create_stat_card(
                buys_row, self.t("buys_today"), 2, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=False
            )
        else:
            self.lbl_buy_today = self._create_stat_card(
                buys_row, self.t("buys_today"), 0, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=False
            )
            self.lbl_buy_month = self._create_stat_card(
                buys_row, self.t("buys_month"), 1, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=False
            )
            self.lbl_buy_all = self._create_stat_card(
                buys_row, self.t("buys_all"), 2, flow_start, flow_end, COLOR_BUY, COLOR_BUY_BG, COLOR_BUY_BORDER, dark=True
            )

        for c in range(3):
            buys_row.columnconfigure(c, weight=1)

        sales_row = tk.Frame(main, bg=BG_APP)
        sales_row.pack(fill="x", pady=(0, 6))

        if is_rtl:
            self.lbl_sale_all = self._create_stat_card(
                sales_row, self.t("sales_all"), 0, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=True
            )
            self.lbl_sale_month = self._create_stat_card(
                sales_row, self.t("sales_month"), 1, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=False
            )
            self.lbl_sale_today = self._create_stat_card(
                sales_row, self.t("sales_today"), 2, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=False
            )
        else:
            self.lbl_sale_today = self._create_stat_card(
                sales_row, self.t("sales_today"), 0, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=False
            )
            self.lbl_sale_month = self._create_stat_card(
                sales_row, self.t("sales_month"), 1, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=False
            )
            self.lbl_sale_all = self._create_stat_card(
                sales_row, self.t("sales_all"), 2, flow_start, flow_end, COLOR_VENTES, COLOR_VENTES_BG, COLOR_VENTES_BORDER, dark=True
            )

        for c in range(3):
            sales_row.columnconfigure(c, weight=1)

        profit_header = tk.Frame(main, bg=BG_APP)
        profit_header.pack(fill="x", pady=(2, 6))

        tk.Label(
            profit_header,
            text=self.t("profit_section"),
            bg=BG_APP,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(side=flow_start, padx=4)

        self.btn_change_pin = FlatButton(
            profit_header,
            text=self.t("change_pin"),
            command=self.change_profit_pin,
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self.btn_change_pin.pack(side=flow_end, padx=6)

        self.btn_toggle_profit = FlatButton(
            profit_header,
            text=self.t("show_profit"),
            command=self.toggle_profit_visibility,
            bg=NAVY_DARK,
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=12,
            pady=3,
            cursor="hand2",
        )
        self.btn_toggle_profit.pack(side=flow_end)

        profit_row = tk.Frame(main, bg=BG_APP)
        profit_row.pack(fill="x", pady=(0, 12))

        if is_rtl:
            self.lbl_profit_all = self._create_profit_card(profit_row, self.t("prof_all"), 0, flow_start, flow_end)
            self.lbl_profit_month = self._create_profit_card(profit_row, self.t("prof_month"), 1, flow_start, flow_end)
            self.lbl_profit_today = self._create_profit_card(profit_row, self.t("prof_today"), 2, flow_start, flow_end)
        else:
            self.lbl_profit_today = self._create_profit_card(profit_row, self.t("prof_today"), 0, flow_start, flow_end)
            self.lbl_profit_month = self._create_profit_card(profit_row, self.t("prof_month"), 1, flow_start, flow_end)
            self.lbl_profit_all = self._create_profit_card(profit_row, self.t("prof_all"), 2, flow_start, flow_end)

        for c in range(3):
            profit_row.columnconfigure(c, weight=1)

        form_card = tk.Frame(
            main,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        form_card.pack(fill="x", pady=(0, 10))

        form_top = tk.Frame(form_card, bg=BG_CARD)
        form_top.pack(fill="x", pady=(0, 8))

        self.lbl_form_title = tk.Label(
            form_top,
            text=self.t("form_new"),
            bg=BG_CARD,
            fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_form_title.pack(side=flow_start)

        type_pills = tk.Frame(form_top, bg="#f1f5f9", padx=3, pady=3)
        type_pills.pack(side=flow_end)

        self.btn_op_sale = FlatButton(
            type_pills,
            text=self.t("sale_type"),
            command=lambda: self._set_op_type("sortie"),
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.btn_op_sale.pack(side=flow_start, padx=3)

        self.btn_op_buy = FlatButton(
            type_pills,
            text=self.t("buy_type"),
            command=lambda: self._set_op_type("entree"),
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.btn_op_buy.pack(side=flow_start)
        self._update_op_type_buttons()

        fields_row = tk.Frame(form_card, bg=BG_CARD)
        fields_row.pack(fill="x")

        btn_box = tk.Frame(fields_row, bg=BG_CARD)
        btn_box.pack(side=flow_end, padx=4, pady=(18, 0))

        self.btn_save = FlatButton(
            btn_box,
            text=self.t("save_btn"),
            command=self.save_operation,
            bg=NAVY_DARK,
            fg="white",
            activebackground=NAVY_HOVER,
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=18,
            pady=7,
            cursor="hand2",
        )
        self.btn_save.pack(side=flow_end)
        self._add_hover(self.btn_save, NAVY_DARK, NAVY_HOVER)

        self.btn_cancel_edit = FlatButton(
            btn_box,
            text=self.t("cancel_btn"),
            command=self.cancel_edit,
            bg="#e2e8f0",
            fg=TEXT_MAIN,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        )

        preview_box = tk.Frame(fields_row, bg=BG_CARD)
        preview_box.pack(side=flow_end, padx=10)
        tk.Label(preview_box, text=self.t("total_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(anchor="center")
        self.lbl_preview = tk.Label(
            preview_box,
            text="0.00",
            bg=BLUE_SOFT,
            fg=NAVY_DARK,
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=5,
            highlightbackground=BLUE_BORDER,
            highlightthickness=1,
        )
        self.lbl_preview.pack()

        price_box = tk.Frame(fields_row, bg=BG_CARD)
        price_box.pack(side=flow_end, padx=5)
        tk.Label(price_box, text=self.t("price_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(anchor=anchor_dir)
        self.entry_price = self._styled_entry(price_box, width=12)
        self.entry_price.pack(ipady=5)

        qty_box = tk.Frame(fields_row, bg=BG_CARD)
        qty_box.pack(side=flow_end, padx=5)
        tk.Label(qty_box, text=self.t("qty_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(anchor=anchor_dir)
        self.entry_qty = self._styled_entry(qty_box, width=8)
        self.entry_qty.insert(0, "1")
        self.entry_qty.pack(ipady=5)

        date_box = tk.Frame(fields_row, bg=BG_CARD)
        date_box.pack(side=flow_end, padx=5)
        tk.Label(date_box, text=self.t("date_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(anchor=anchor_dir)
        self.entry_date = self._styled_entry(date_box, width=11)
        self.entry_date.insert(0, date.today().isoformat())
        self.entry_date.pack(ipady=5)

        client_box = tk.Frame(fields_row, bg=BG_CARD)
        client_box.pack(side=flow_start, fill="x", expand=True, padx=4)
        tk.Label(client_box, text=self.t("client_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.entry_client = ttk.Combobox(client_box, font=(FONT_FAMILY, 10), justify=entry_justify, style="Modern.TCombobox")
        self.entry_client.pack(fill="x", ipady=2)

        item_box = tk.Frame(fields_row, bg=BG_CARD)
        item_box.pack(side=flow_start, fill="x", expand=True, padx=6)
        tk.Label(item_box, text=self.t("item_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.entry_item = ttk.Combobox(item_box, font=(FONT_FAMILY, 10), justify=entry_justify, style="Modern.TCombobox")
        self.entry_item.pack(fill="x", ipady=2)
        self.entry_item.bind("<KeyRelease>", self._filter_item_suggestions)

        for w in (self.entry_qty, self.entry_price):
            w.bind("<KeyRelease>", self._update_preview)
        for w in (self.entry_client, self.entry_item, self.entry_qty, self.entry_price, self.entry_date):
            w.bind("<Return>", lambda e: self.save_operation())

        filter_row = tk.Frame(main, bg=BG_APP)
        filter_row.pack(fill="x", pady=(0, 8))

        tk.Label(filter_row, text=self.t("search_lbl"), bg=BG_APP, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold")).pack(
            side=flow_start, padx=(0, 4)
        )
        self.entry_search = self._styled_entry(filter_row, width=26, justify=entry_justify, textvariable=self.search_var)
        self.entry_search.pack(side=flow_start, ipady=5, padx=6)
        self.entry_search.bind("<KeyRelease>", lambda e: self.refresh_data())

        for t_key, val in [("f_all", "all"), ("f_sales", "sortie"), ("f_buys", "entree")]:
            btn = FlatButton(
                filter_row,
                text=self.t(t_key),
                command=lambda v=val: self._set_type_filter(v),
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
            )
            btn.pack(side=flow_start, padx=2)
            self.type_buttons[val] = btn

        self.custom_range_frame = tk.Frame(filter_row, bg=BG_APP)
        tk.Label(self.custom_range_frame, text=self.t("from_lbl"), bg=BG_APP, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(
            side=flow_start, padx=(8, 4)
        )
        self.entry_from = self._styled_entry(self.custom_range_frame, width=10)
        self.entry_from.insert(0, date.today().replace(day=1).isoformat())
        self.entry_from.pack(side=flow_start, ipady=4)

        tk.Label(self.custom_range_frame, text=self.t("to_lbl"), bg=BG_APP, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(
            side=flow_start, padx=(6, 4)
        )
        self.entry_to = self._styled_entry(self.custom_range_frame, width=10)
        self.entry_to.insert(0, date.today().isoformat())
        self.entry_to.pack(side=flow_start, ipady=4)

        FlatButton(
            self.custom_range_frame,
            text=self.t("apply_btn"),
            command=self.refresh_data,
            bg=NAVY_DARK,
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side=flow_start, padx=6)

        if self.filter_period.get() == "custom":
            self.custom_range_frame.pack(side=flow_start)

        btn_del = FlatButton(
            filter_row,
            text=self.t("del_btn"),
            command=self.delete_selected,
            bg=BG_CARD,
            fg=COLOR_BUY,
            activebackground=COLOR_BUY_BG,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground="#fecaca",
            padx=12,
            pady=4,
            cursor="hand2",
        )
        btn_del.pack(side=flow_end)

        self._update_filter_buttons()

        table_card = tk.Frame(main, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        if is_rtl:
            columns = ("total", "price", "qty", "item", "client", "type", "date", "id")
        else:
            columns = ("id", "date", "type", "client", "item", "qty", "price", "total")

        self.tree = ttk.Treeview(
            table_card, columns=columns, show="headings", style="Modern.Treeview", selectmode="extended"
        )

        self.headers = {
            "total": self.t("total_lbl"),
            "price": self.t("price_lbl"),
            "qty": self.t("qty_lbl"),
            "item": self.t("item_lbl"),
            "client": self.t("client_lbl"),
            "type": self.t("col_type"),
            "date": self.t("date_lbl"),
            "id": "#",
        }
        widths = {"total": 100, "price": 95, "qty": 65, "item": 215, "client": 145, "type": 120, "date": 95, "id": 45}

        for col in columns:
            self.tree.heading(col, text=self.headers[col], command=lambda c=col: self._sort_by_column(c))
            self.tree.column(col, width=widths[col], anchor="center")

        self.tree.tag_configure("sortie", background=BG_CARD, foreground=COLOR_SALE)
        self.tree.tag_configure("entree", background=BG_CARD, foreground=COLOR_BUY)

        self.tree.bind("<Double-1>", self._on_row_double_click)
        self.tree.bind("<Delete>", lambda e: self.delete_selected())

        scrollbar = ttk.Scrollbar(
            table_card, orient="vertical", command=self.tree.yview, style="Modern.Vertical.TScrollbar"
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _create_kpi_card(self, parent, title, col, dark=False, anchor_dir="w"):
        bg = COLOR_BLUE_DARK if dark else BLUE_SOFT
        fg_title = "#dbeafe" if dark else COLOR_PRIMARY
        fg_val = "white" if dark else COLOR_BLUE_DARK
        fg_sub = "#bfdbfe" if dark else TEXT_MUTED
        border = COLOR_BLUE_DARK if dark else BLUE_BORDER

        card = tk.Frame(parent, bg=bg, highlightbackground=border, highlightthickness=1, padx=14, pady=6)
        card.grid(row=0, column=col, sticky="ew", padx=5)

        tk.Label(card, text=title, bg=bg, fg=fg_title, font=(FONT_FAMILY, 8, "bold")).pack(anchor=anchor_dir)
        lbl_net = tk.Label(card, text="0.00", bg=bg, fg=fg_val, font=(FONT_FAMILY, 14, "bold"))
        lbl_net.pack(anchor=anchor_dir, pady=(1, 1))
        lbl_sub = tk.Label(card, text="", bg=bg, fg=fg_sub, font=(FONT_FAMILY, 8))
        lbl_sub.pack(anchor=anchor_dir)
        return lbl_net, lbl_sub, dark

    def _create_stat_card(self, parent, title, col, flow_start, flow_end, accent_color, soft_bg, soft_border, dark=False):
        bg = accent_color if dark else soft_bg
        fg_title = "white" if dark else accent_color
        fg_val = "white" if dark else accent_color
        border = accent_color if dark else soft_border

        card = tk.Frame(parent, bg=bg, highlightbackground=border, highlightthickness=1, padx=14, pady=5)
        card.grid(row=0, column=col, sticky="ew", padx=5)

        tk.Label(card, text=title, bg=bg, fg=fg_title, font=(FONT_FAMILY, 8, "bold")).pack(side=flow_start)
        lbl_val = tk.Label(card, text="0.00", bg=bg, fg=fg_val, font=(FONT_FAMILY, 11, "bold"))
        lbl_val.pack(side=flow_end)
        return lbl_val

    def _create_profit_card(self, parent, title, col, flow_start, flow_end):
        card = tk.Frame(
            parent, bg=COLOR_SALE_BG, highlightbackground=COLOR_SALE_BORDER, highlightthickness=1, padx=14, pady=6
        )
        card.grid(row=0, column=col, sticky="ew", padx=5)

        tk.Label(card, text=title, bg=COLOR_SALE_BG, fg=COLOR_SALE, font=(FONT_FAMILY, 8, "bold")).pack(side=flow_start)
        lbl_val = tk.Label(card, text="••••••", bg=COLOR_SALE_BG, fg=COLOR_SALE, font=(FONT_FAMILY, 11, "bold"))
        lbl_val.pack(side=flow_end)
        return lbl_val

    def _verify_pin(self, pin: str) -> bool:
        with sqlite3.connect(DB_NAME) as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = 'profit_pin_hash'").fetchone()
        saved_hash = row[0] if row else hash_pin(DEFAULT_PIN)
        return hash_pin(pin) == saved_hash

    def toggle_profit_visibility(self):
        if self.profit_visible:
            self.profit_visible = False
            self._render_profit_cards()
            return

        pin = simpledialog.askstring(self.t("pin_title"), self.t("pin_prompt"), show="*", parent=self)
        if pin is None:
            return
        if self._verify_pin(pin):
            self.profit_visible = True
            self._render_profit_cards()
        else:
            messagebox.showerror(self.t("err"), self.t("pin_wrong"))

    def change_profit_pin(self):
        old_pin = simpledialog.askstring(self.t("pin_change_title"), self.t("pin_old"), show="*", parent=self)
        if old_pin is None:
            return
        if not self._verify_pin(old_pin):
            messagebox.showerror(self.t("err"), self.t("pin_old_wrong"))
            return

        new_pin = simpledialog.askstring(self.t("pin_change_title"), self.t("pin_new"), show="*", parent=self)
        if not new_pin:
            return
        confirm_pin = simpledialog.askstring(self.t("pin_change_title"), self.t("pin_confirm"), show="*", parent=self)
        if new_pin != confirm_pin:
            messagebox.showerror(self.t("err"), self.t("pin_mismatch"))
            return

        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('profit_pin_hash', ?)",
                (hash_pin(new_pin),),
            )
            conn.commit()
        messagebox.showinfo(self.t("done"), self.t("pin_saved"))

    def _render_profit_cards(self):
        p_today, p_month, p_all = self.profit_values
        if self.profit_visible:
            self.btn_toggle_profit.config(text=self.t("hide_profit"), bg="#475569")
            for lbl, val in [
                (self.lbl_profit_today, p_today),
                (self.lbl_profit_month, p_month),
                (self.lbl_profit_all, p_all),
            ]:
                color = COLOR_BUY if val < 0 else COLOR_SALE
                lbl.config(text=f"{val:,.2f}", fg=color)
        else:
            self.btn_toggle_profit.config(text=self.t("show_profit"), bg=COLOR_SALE)
            for lbl in (self.lbl_profit_today, self.lbl_profit_month, self.lbl_profit_all):
                lbl.config(text="••••••", fg=COLOR_SALE)

    def _set_op_type(self, value):
        self.op_type_var.set(value)
        self._update_op_type_buttons()

    def _update_op_type_buttons(self):
        if self.op_type_var.get() == "sortie":
            self.btn_op_sale.config(bg=COLOR_SALE, fg="white")
            self.btn_op_buy.config(bg="#f1f5f9", fg=COLOR_BUY)
        else:
            self.btn_op_buy.config(bg=COLOR_BUY, fg="white")
            self.btn_op_sale.config(bg="#f1f5f9", fg=COLOR_SALE)

    def _set_period_filter(self, val):
        self.filter_period.set(val)
        self._update_filter_buttons()
        flow_start = "right" if self.lang == "ar" else "left"
        if val == "custom":
            self.custom_range_frame.pack(side=flow_start)
        else:
            self.custom_range_frame.pack_forget()
        self.refresh_data()

    def _set_type_filter(self, val):
        self.filter_type.set(val)
        self._update_filter_buttons()
        self.refresh_data()

    def _update_filter_buttons(self):
        for val, (card, lbl_t, lbl_s) in self.period_cards.items():
            if self.filter_period.get() == val:
                card.config(bg=BLUE_SOFT, highlightbackground=BLUE_BORDER)
                lbl_t.config(bg=BLUE_SOFT, fg=NAVY_DARK)
                lbl_s.config(bg=BLUE_SOFT, fg=COLOR_PRIMARY)
            else:
                card.config(bg=BG_CARD, highlightbackground=BORDER_COLOR)
                lbl_t.config(bg=BG_CARD, fg=TEXT_MAIN)
                lbl_s.config(bg=BG_CARD, fg=TEXT_MUTED)

        for val, btn in self.type_buttons.items():
            if self.filter_type.get() == val:
                active_bg = COLOR_SALE if val == "sortie" else (COLOR_BUY if val == "entree" else COLOR_PRIMARY)
                btn.config(bg=active_bg, fg="white", highlightthickness=0)
            else:
                idle_fg = COLOR_SALE if val == "sortie" else (COLOR_BUY if val == "entree" else TEXT_MAIN)
                btn.config(bg=BG_CARD, fg=idle_fg, highlightthickness=1, highlightbackground=BORDER_COLOR)

    def _filter_item_suggestions(self, event=None):
        if event and event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"):
            return
        typed = self.entry_item.get().strip().lower()
        if not typed:
            self.entry_item["values"] = self.all_items
        else:
            self.entry_item["values"] = [i for i in self.all_items if typed in i.lower()]

    def _update_preview(self, event=None):
        try:
            qty = float(self.entry_qty.get().strip())
            price = float(self.entry_price.get().strip())
            total = max(0.0, qty * price)
            self.lbl_preview.config(text=f"{total:,.2f}")
        except ValueError:
            self.lbl_preview.config(text="0.00")

    def _reset_form(self):
        self.editing_id = None
        self.lbl_form_title.config(text=self.t("form_new"), fg=TEXT_MAIN)
        self.btn_save.config(text=self.t("save_btn"), bg=NAVY_DARK)
        self._add_hover(self.btn_save, NAVY_DARK, NAVY_HOVER)
        self.btn_cancel_edit.pack_forget()

        self.entry_client.set("")
        self.entry_item.set("")
        self.entry_qty.delete(0, tk.END)
        self.entry_qty.insert(0, "1")
        self.entry_price.delete(0, tk.END)
        self.entry_date.delete(0, tk.END)
        self.entry_date.insert(0, date.today().isoformat())
        self.lbl_preview.config(text="0.00")
        self.entry_item.focus_set()

    def cancel_edit(self):
        self._reset_form()

    def _get_selected_id(self, tree_item) -> str:
        vals = self.tree.item(tree_item, "values")
        return vals[-1] if self.lang == "ar" else vals[0]

    def _on_row_double_click(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        op_id = self._get_selected_id(selected[0])
        with sqlite3.connect(DB_NAME) as conn:
            row = conn.execute(
                "SELECT id, op_date, op_type, COALESCE(client_name, ''), item_name, quantity, unit_price FROM operations WHERE id = ?",
                (op_id,),
            ).fetchone()
        if not row:
            return

        rid, op_date, op_type, client_name, item_name, qty, price = row
        self.editing_id = rid
        self._set_op_type(op_type)

        self.entry_date.delete(0, tk.END)
        self.entry_date.insert(0, op_date)
        self.entry_client.set(client_name)
        self.entry_item.set(item_name)
        self.entry_qty.delete(0, tk.END)
        self.entry_qty.insert(0, f"{qty:g}")
        self.entry_price.delete(0, tk.END)
        self.entry_price.insert(0, f"{price:g}")
        self._update_preview()

        self.lbl_form_title.config(text=f"{self.t('form_edit')}{rid}", fg=COLOR_PRIMARY)
        self.btn_save.config(text=self.t("update_btn"), bg=COLOR_SALE)
        self._add_hover(self.btn_save, COLOR_SALE, "#047857")
        flow_end = "left" if self.lang == "ar" else "right"
        self.btn_cancel_edit.pack(side=flow_end, padx=6)
        self.entry_item.focus_set()

    def save_operation(self):
        op_date = self.entry_date.get().strip()
        client_name = self.entry_client.get().strip()
        item_name = self.entry_item.get().strip()
        op_type = self.op_type_var.get()

        try:
            datetime.strptime(op_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(self.t("err"), self.t("err_date"))
            return

        if not item_name:
            messagebox.showerror(self.t("err"), self.t("err_item"))
            return

        try:
            qty = float(self.entry_qty.get().strip())
            price = float(self.entry_price.get().strip())
            if qty <= 0 or price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(self.t("err"), self.t("err_nums"))
            return

        total = qty * price

        with sqlite3.connect(DB_NAME) as conn:
            if self.editing_id is not None:
                conn.execute(
                    """
                    UPDATE operations
                    SET op_date = ?, op_type = ?, client_name = ?, item_name = ?, quantity = ?, unit_price = ?, total = ?
                    WHERE id = ?
                    """,
                    (op_date, op_type, client_name, item_name, qty, price, total, self.editing_id),
                )
            else:
                conn.execute(
                    "INSERT INTO operations (op_date, op_type, client_name, item_name, quantity, unit_price, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (op_date, op_type, client_name, item_name, qty, price, total),
                )
            conn.commit()

        self._reset_form()
        self.refresh_data()

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self.t("warn"), self.t("warn_del"))
            return
        ids = [self._get_selected_id(item) for item in selected]
        msg = self.t("confirm_del_1") if len(ids) == 1 else self.t("confirm_del_n").format(n=len(ids))
        if not messagebox.askyesno(self.t("confirm"), msg):
            return
        pin = simpledialog.askstring(self.t("pin_title"), self.t("pin_del_prompt"), show="*", parent=self)
        if pin is None:
            return
        if not self._verify_pin(pin):
            messagebox.showerror(self.t("err"), self.t("pin_wrong"))
            return
        placeholders = ",".join("?" for _ in ids)
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(f"DELETE FROM operations WHERE id IN ({placeholders})", ids)
            conn.commit()
        if str(self.editing_id) in [str(i) for i in ids]:
            self._reset_form()
        self.refresh_data()

    def _build_where_clause(self):
        today_str = date.today().isoformat()
        month_prefix = today_str[:7] + "%"
        conditions = []
        params = []

        period = self.filter_period.get()
        if period == "today":
            conditions.append("op_date = ?")
            params.append(today_str)
        elif period == "month":
            conditions.append("op_date LIKE ?")
            params.append(month_prefix)
        elif period == "custom":
            d_from = self.entry_from.get().strip()
            d_to = self.entry_to.get().strip()
            try:
                if d_from:
                    datetime.strptime(d_from, "%Y-%m-%d")
                    conditions.append("op_date >= ?")
                    params.append(d_from)
                if d_to:
                    datetime.strptime(d_to, "%Y-%m-%d")
                    conditions.append("op_date <= ?")
                    params.append(d_to)
            except ValueError:
                messagebox.showerror(self.t("err"), self.t("err_date"))

        if self.filter_type.get() != "all":
            conditions.append("op_type = ?")
            params.append(self.filter_type.get())

        search_q = self.search_var.get().strip()
        if search_q:
            conditions.append("(item_name LIKE ? OR COALESCE(client_name, '') LIKE ?)")
            params.extend([f"%{search_q}%", f"%{search_q}%"])

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        return where_sql, params

    def refresh_data(self):
        today_str = date.today().isoformat()
        month_prefix = today_str[:7] + "%"
        self.lbl_today_header.config(text=f"{self.t('today_lbl')}: {today_str}")

        where_sql, params = self._build_where_clause()

        with sqlite3.connect(DB_NAME) as conn:
            s_today, p_today, s_month, p_month, s_all, p_all = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN op_date = ? AND op_type = 'sortie' THEN total ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN op_date = ? AND op_type = 'entree' THEN total ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN op_date LIKE ? AND op_type = 'sortie' THEN total ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN op_date LIKE ? AND op_type = 'entree' THEN total ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN op_type = 'sortie' THEN total ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN op_type = 'entree' THEN total ELSE 0 END), 0)
                FROM operations
                """,
                (today_str, today_str, month_prefix, month_prefix),
            ).fetchone()

            self.profit_values = (s_today - p_today, s_month - p_month, s_all - p_all)

            rows = conn.execute(
                f"SELECT id, op_date, op_type, COALESCE(client_name, ''), item_name, quantity, unit_price, total FROM operations {where_sql} ORDER BY op_date DESC, id DESC",
                params,
            ).fetchall()

            self.all_items = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT item_name FROM operations ORDER BY item_name COLLATE NOCASE"
                ).fetchall()
            ]
            self.entry_item["values"] = self.all_items

            clients_from_ops = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT client_name FROM operations WHERE TRIM(COALESCE(client_name, '')) != '' ORDER BY client_name COLLATE NOCASE"
                ).fetchall()
            ]
            clients_from_credits = []
            try:
                clients_from_credits = [
                    r[0]
                    for r in conn.execute(
                        "SELECT DISTINCT party_name FROM credits WHERE TRIM(COALESCE(party_name, '')) != '' ORDER BY party_name COLLATE NOCASE"
                    ).fetchall()
                ]
            except sqlite3.Error:
                pass
            self.entry_client["values"] = sorted(set(clients_from_ops + clients_from_credits), key=str.lower)

        for card_info, sales, purchases in [
            (self.card_today, s_today, p_today),
            (self.card_month, s_month, p_month),
            (self.card_all, s_all, p_all),
        ]:
            lbl_recette, lbl_sub, is_dark = card_info
            if is_dark:
                lbl_recette.config(text=f"{sales:,.2f}", fg="white")
            else:
                lbl_recette.config(text=f"{sales:,.2f}", fg=COLOR_BLUE_DARK)
            lbl_sub.config(text=f"{self.t('sales_short')}: {sales:,.2f}   •   {self.t('buys_short')}: {purchases:,.2f}")

        self.lbl_buy_today.config(text=f"{p_today:,.2f}")
        self.lbl_buy_month.config(text=f"{p_month:,.2f}")
        self.lbl_buy_all.config(text=f"{p_all:,.2f}")

        self.lbl_sale_today.config(text=f"{s_today:,.2f}")
        self.lbl_sale_month.config(text=f"{s_month:,.2f}")
        self.lbl_sale_all.config(text=f"{s_all:,.2f}")

        self._render_profit_cards()

        for row in self.tree.get_children():
            self.tree.delete(row)

        filtered_sales = 0.0
        filtered_purchases = 0.0
        for r in rows:
            op_id, op_date, op_type, client_name, item_name, qty, price, total = r
            if op_type == "sortie":
                filtered_sales += total
                type_label = self.t("sale_type")
            else:
                filtered_purchases += total
                type_label = self.t("buy_type")

            if self.lang == "ar":
                vals = (f"{total:,.2f}", f"{price:,.2f}", f"{qty:g}", item_name, client_name, type_label, op_date, op_id)
            else:
                vals = (op_id, op_date, type_label, client_name, item_name, f"{qty:g}", f"{price:,.2f}", f"{total:,.2f}")

            self.tree.insert("", "end", values=vals, tags=(op_type,))

        filtered_net = filtered_sales - filtered_purchases
        self.lbl_status_top.config(
            text=f"{self.t('status_ops')}: {len(rows)}   |   {self.t('status_net')}: {filtered_net:,.2f}"
        )

        if self.sort_col:
            self._apply_sort(self.sort_col, self.sort_reverse)

    def _sort_by_column(self, col):
        if self.sort_col == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_col = col
            self.sort_reverse = False
        self._apply_sort(col, self.sort_reverse)

    def _apply_sort(self, col, reverse):
        numeric_cols = {"total", "price", "qty", "id"}
        items = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]

        def sort_key(pair):
            val = pair[0].replace(",", "")
            if col in numeric_cols:
                try:
                    return float(val)
                except ValueError:
                    return 0.0
            return val.lower()

        items.sort(key=sort_key, reverse=reverse)
        for index, (_, k) in enumerate(items):
            self.tree.move(k, "", index)

    def open_stock_window(self):
        win = tk.Toplevel(self)
        win.title(self.t("stock_win_title"))
        win.geometry("780x500")
        win.configure(bg=BG_APP)

        tk.Label(
            win,
            text=self.t("stock_win_hdr"),
            bg=NAVY_DARK,
            fg="white",
            font=("Segoe UI", 12, "bold"),
            pady=12,
            padx=18,
        ).pack(fill="x")

        wrap = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=16, pady=16)

        is_rtl = self.lang == "ar"
        cols = ("stock", "out_qty", "in_qty", "item") if is_rtl else ("item", "in_qty", "out_qty", "stock")
        tree = ttk.Treeview(wrap, columns=cols, show="headings", style="Modern.Treeview")
        titles = {
            "stock": self.t("stock_rem"),
            "out_qty": self.t("stock_out"),
            "in_qty": self.t("stock_in"),
            "item": self.t("item_lbl"),
        }
        widths = {"stock": 130, "out_qty": 130, "in_qty": 130, "item": 290}
        for c in cols:
            tree.heading(c, text=titles[c])
            tree.column(c, width=widths[c], anchor="center")

        tree.tag_configure("low", background=COLOR_BUY_BG, foreground="#991b1b")
        tree.tag_configure("warn", background=COLOR_WARN_BG, foreground="#92400e")
        tree.tag_configure("ok", background=BG_CARD, foreground=COLOR_SALE)

        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview, style="Modern.Vertical.TScrollbar")
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        with sqlite3.connect(DB_NAME) as conn:
            rows = conn.execute(
                """
                SELECT
                    item_name,
                    COALESCE(SUM(CASE WHEN op_type = 'entree' THEN quantity ELSE 0 END), 0) AS in_q,
                    COALESCE(SUM(CASE WHEN op_type = 'sortie' THEN quantity ELSE 0 END), 0) AS out_q
                FROM operations
                GROUP BY item_name
                ORDER BY (in_q - out_q) ASC, item_name COLLATE NOCASE
                """
            ).fetchall()

        for item_name, in_q, out_q in rows:
            stock = in_q - out_q
            tag = "low" if stock <= 0 else ("warn" if stock <= 5 else "ok")
            vals = (
                (f"{stock:g}", f"{out_q:g}", f"{in_q:g}", item_name)
                if is_rtl
                else (item_name, f"{in_q:g}", f"{out_q:g}", f"{stock:g}")
            )
            tree.insert("", "end", values=vals, tags=(tag,))

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title=self.t("export_title"),
            defaultextension=".csv",
            initialfile=f"operations_{date.today().isoformat()}.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["#", self.t("date_lbl"), self.t("col_type"), self.t("client_lbl"), self.t("item_lbl"), self.t("qty_lbl"), self.t("price_lbl"), self.t("total_lbl")])
            for k in self.tree.get_children(""):
                v = list(self.tree.item(k, "values"))
                row = list(reversed(v)) if self.lang == "ar" else v
                writer.writerow(row)
        messagebox.showinfo(self.t("done"), self.t("export_ok"))

    def backup_db(self):
        path = filedialog.asksaveasfilename(
            title=self.t("backup_title"),
            defaultextension=".db",
            initialfile=f"recette_stock_backup_{date.today().isoformat()}.db",
            filetypes=[("SQLite DB", "*.db")],
        )
        if not path:
            return
        shutil.copy2(DB_NAME, path)
        messagebox.showinfo(self.t("done"), self.t("backup_ok"))

    def open_about_window(self):
        win = tk.Toplevel(self)
        win.title(self.t("about_title"))
        win.geometry("460x380")
        win.resizable(False, False)
        win.configure(bg=BG_APP)
        win.transient(self)
        win.grab_set()

        card = tk.Frame(
            win,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=24,
            pady=20,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        tk.Label(
            card,
            text=APP_NAME,
            bg=BG_CARD,
            fg=NAVY_DARK,
            font=("Segoe UI", 14, "bold"),
            wraplength=390,
            justify="center",
        ).pack(pady=(2, 4))

        tk.Label(
            card,
            text=self.t("about_ver"),
            bg=BLUE_SOFT,
            fg=COLOR_PRIMARY,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=2,
            highlightbackground=BLUE_BORDER,
            highlightthickness=1,
        ).pack(pady=(0, 8))

        tk.Label(
            card,
            text=self.t("about_desc"),
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            wraplength=380,
            justify="center",
        ).pack(pady=(0, 12))

        tk.Frame(card, bg=BORDER_COLOR, height=1).pack(fill="x", pady=(0, 12))

        tk.Label(
            card,
            text=self.t("about_org"),
            bg=BG_CARD,
            fg=NAVY_DARK,
            font=("Segoe UI", 11, "bold"),
            wraplength=380,
            justify="center",
        ).pack(pady=(0, 8))

        tk.Label(
            card,
            text=self.t("about_sup"),
            bg=BG_CARD,
            fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
            justify="center",
        ).pack(pady=(0, 8))

        tk.Label(
            card,
            text=self.t("about_phone"),
            bg=BLUE_SOFT,
            fg=NAVY_DARK,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            highlightbackground=BLUE_BORDER,
            highlightthickness=1,
        ).pack(pady=(4, 16))

        btn_close = FlatButton(
            card,
            text=self.t("close_btn"),
            command=win.destroy,
            bg=NAVY_DARK,
            fg="white",
            activebackground=NAVY_HOVER,
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
        )
        btn_close.pack()
        self._add_hover(btn_close, NAVY_DARK, NAVY_HOVER)


if __name__ == "__main__":
    enable_high_dpi()
    init_db()
    if not is_activated():
        act = ActivationWindow()
        act.mainloop()
        if not act.activated:
            sys.exit(0)
    app = App()
    app.mainloop()