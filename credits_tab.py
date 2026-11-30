"""
Tkinter / ttk Tab Module for Client & Supplier Credits (Crédit Client & Crédit Fournisseur),
designed for Smart Speed Manager (SSM) on both Windows and macOS.
"""

from __future__ import annotations

import csv
import platform
import sqlite3
from datetime import date, datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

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


class CreditFlatButton(tk.Label):
    """Cross-platform button using tk.Label so bg/fg colors render properly on macOS and Windows."""

    def __init__(self, master=None, command=None, activebackground=None, activeforeground=None, relief=None, **kwargs):
        self._command = command
        kwargs.setdefault("cursor", "hand2")
        super().__init__(master, **kwargs)
        self.bind("<Button-1>", self._on_click)

    def _on_click(self, event=None):
        if self._command is not None:
            self._command()

    def configure(self, cnf=None, **kwargs):
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        kwargs.pop("activebackground", None)
        kwargs.pop("activeforeground", None)
        kwargs.pop("relief", None)
        return super().configure(cnf, **kwargs)

    config = configure


CREDIT_TRANSLATIONS = {
    "title": {"fr": "Gestion des Crédits (Clients & Fournisseurs)", "ar": "إدارة الديون (كريدي الزبائن والموردين)"},
    "kpi_client": {"fr": "CRÉDIT CLIENTS (À RECEVOIR)", "ar": "كريدي الزبائن (الباقي عند الناس)"},
    "kpi_fourn": {"fr": "CRÉDIT FOURNISSEURS (À PAYER)", "ar": "كريدي الموردين (الباقي للموردين)"},
    "kpi_net": {"fr": "BALANCE CRÉDITS", "ar": "صافي الديون"},
    "form_new": {"fr": "Nouveau crédit", "ar": "إضافة دين جديد"},
    "type_client": {"fr": "Crédit Client", "ar": "كريدي زبون"},
    "type_fourn": {"fr": "Crédit Fournisseur", "ar": "كريدي مورد"},
    "name_lbl": {"fr": "Nom (Client / Fournisseur)", "ar": "الاسم (زبون / مورد)"},
    "phone_lbl": {"fr": "Téléphone", "ar": "الهاتف"},
    "desc_lbl": {"fr": "Désignation / Note", "ar": "البيان / ملاحظة"},
    "date_lbl": {"fr": "Date", "ar": "التاريخ"},
    "total_lbl": {"fr": "Montant total", "ar": "المبلغ الإجمالي"},
    "paid_lbl": {"fr": "Avance / Payé", "ar": "المدفوع / تسبيق"},
    "save_btn": {"fr": "+ Enregistrer", "ar": "+ حفظ"},
    "search_lbl": {"fr": "Recherche :", "ar": "بحث:"},
    "f_all": {"fr": "Tout", "ar": "الكل"},
    "f_client": {"fr": "Clients", "ar": "الزبائن"},
    "f_fourn": {"fr": "Fournisseurs", "ar": "الموردين"},
    "f_unpaid": {"fr": "Non soldés", "ar": "غير مسددة"},
    "pay_btn": {"fr": "+ Versement", "ar": "+ إضافة دفعة"},
    "del_btn": {"fr": "Supprimer", "ar": "حذف"},
    "export_btn": {"fr": "Exporter CSV", "ar": "تصدير CSV"},
    "col_type": {"fr": "Type", "ar": "النوع"},
    "col_rem": {"fr": "Reste", "ar": "الباقي"},
    "status_paid": {"fr": "Soldé", "ar": "خالص"},
    "err": {"fr": "Erreur", "ar": "خطأ"},
    "warn": {"fr": "Attention", "ar": "تنبيه"},
    "done": {"fr": "Succès", "ar": "تم"},
    "confirm": {"fr": "Confirmation", "ar": "تأكيد"},
    "err_name": {"fr": "Veuillez saisir le nom du client ou fournisseur.", "ar": "يرجى إدخال اسم الزبون أو المورد."},
    "err_date": {"fr": "Format de date requis : YYYY-MM-DD", "ar": "صيغة التاريخ يجب أن تكون YYYY-MM-DD"},
    "err_nums": {"fr": "Veuillez saisir des montants valides.", "ar": "يرجى إدخال مبالغ صحيحة."},
    "err_overpay": {"fr": "Le montant payé dépasse le total.", "ar": "المبلغ المدفوع أكبر من الإجمالي."},
    "select_row": {"fr": "Sélectionnez une ligne d'abord.", "ar": "اختر سطراً من الجدول أولاً."},
    "pay_title": {"fr": "Nouveau versement", "ar": "إضافة دفعة جديدة"},
    "pay_prompt": {"fr": "Montant du versement (Reste: {rem}) :", "ar": "مبلغ الدفعة (الباقي: {rem}):"},
    "confirm_del": {"fr": "Supprimer la/les ligne(s) sélectionnée(s) ?", "ar": "هل تريد حذف السطر/الأسطر المحددة؟"},
    "export_ok": {"fr": "Crédits exportés avec succès.", "ar": "تم تصدير الديون بنجاح."},
    "sync_client": {"fr": "Paiement Crédit Client", "ar": "دفعة كريدي زبون"},
    "sync_fourn": {"fr": "Paiement Crédit Fournisseur", "ar": "دفعة كريدي مورد"},
}


class CreditsFrame(tk.Frame):
    """Embedded Client & Fournisseur Credits tab frame."""

    def __init__(self, master, db_path: Path, lang: str = "fr", verify_pin_cb=None, on_sync=None):
        super().__init__(master, bg=BG_APP)
        self.db_path = db_path
        self.lang = lang
        self.verify_pin_cb = verify_pin_cb
        self.on_sync = on_sync

        self.party_type_var = tk.StringVar(value="client")
        self.filter_var = tk.StringVar(value="all")
        self.search_var = tk.StringVar()
        self.type_btns = {}
        self.filter_btns = {}

        self._init_table()
        self.shell = None
        self._build_ui()
        self.refresh_data()

    def t(self, key: str) -> str:
        return CREDIT_TRANSLATIONS[key]["ar" if self.lang == "ar" else "fr"]

    def set_language(self, lang: str):
        self.lang = lang
        self._build_ui()
        self.refresh_data()

    def _init_table(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS credits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    credit_date TEXT NOT NULL,
                    party_type TEXT NOT NULL CHECK(party_type IN ('client', 'fournisseur')),
                    party_name TEXT NOT NULL,
                    phone TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    total_amount REAL NOT NULL,
                    paid_amount REAL NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def _styled_entry(self, parent, width=16, justify="left", textvariable=None):
        return tk.Entry(
            parent,
            font=(FONT_FAMILY, 10),
            width=width,
            justify=justify,
            textvariable=textvariable,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INPUT_BORDER,
            highlightcolor=NAVY_DARK,
        )

    def _build_ui(self):
        if self.shell is not None:
            self.shell.destroy()

        is_rtl = self.lang == "ar"
        anchor_dir = "e" if is_rtl else "w"
        flow_start = "right" if is_rtl else "left"
        flow_end = "left" if is_rtl else "right"
        entry_justify = "right" if is_rtl else "left"

        self.shell = tk.Frame(self, bg=BG_APP, padx=22, pady=16)
        self.shell.pack(fill="both", expand=True)

        # Top header
        top = tk.Frame(self.shell, bg=BG_APP)
        top.pack(fill="x", pady=(0, 10))
        tk.Label(top, text=self.t("title"), bg=BG_APP, fg=TEXT_MAIN, font=(FONT_FAMILY, 15, "bold")).pack(
            side=flow_start
        )
        CreditFlatButton(
            top,
            text=self.t("export_btn"),
            command=self._export_csv,
            bg=BG_CARD,
            fg=NAVY_DARK,
            font=(FONT_FAMILY, 9, "bold"),
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=12,
            pady=5,
        ).pack(side=flow_end)

        # KPI Row
        kpis = tk.Frame(self.shell, bg=BG_APP)
        kpis.pack(fill="x", pady=(0, 10))
        kpis.columnconfigure((0, 1, 2), weight=1)

        self.lbl_kpi_client = self._kpi_card(
            kpis, self.t("kpi_client"), 2 if is_rtl else 0, BLUE_SOFT, BLUE_BORDER, COLOR_PRIMARY, COLOR_BLUE_DARK, anchor_dir
        )
        self.lbl_kpi_fourn = self._kpi_card(
            kpis, self.t("kpi_fourn"), 1, COLOR_BUY_BG, COLOR_BUY_BORDER, COLOR_BUY, COLOR_BUY, anchor_dir
        )
        self.lbl_kpi_net = self._kpi_card(
            kpis, self.t("kpi_net"), 0 if is_rtl else 2, COLOR_SALE_BG, COLOR_SALE_BORDER, COLOR_SALE, COLOR_SALE, anchor_dir
        )

        # Form Card
        form = tk.Frame(self.shell, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=16, pady=12)
        form.pack(fill="x", pady=(0, 10))

        form_top = tk.Frame(form, bg=BG_CARD)
        form_top.pack(fill="x", pady=(0, 8))
        tk.Label(form_top, text=self.t("form_new"), bg=BG_CARD, fg=TEXT_MAIN, font=(FONT_FAMILY, 10, "bold")).pack(
            side=flow_start
        )

        pills = tk.Frame(form_top, bg="#f1f5f9", padx=3, pady=3)
        pills.pack(side=flow_end)

        self.type_btns["client"] = CreditFlatButton(
            pills,
            text=self.t("type_client"),
            command=lambda: self._set_party_type("client"),
            font=(FONT_FAMILY, 9, "bold"),
            padx=12,
            pady=4,
        )
        self.type_btns["client"].pack(side=flow_start, padx=3)

        self.type_btns["fournisseur"] = CreditFlatButton(
            pills,
            text=self.t("type_fourn"),
            command=lambda: self._set_party_type("fournisseur"),
            font=(FONT_FAMILY, 9, "bold"),
            padx=12,
            pady=4,
        )
        self.type_btns["fournisseur"].pack(side=flow_start)
        self._update_party_buttons()

        fields = tk.Frame(form, bg=BG_CARD)
        fields.pack(fill="x")

        # Save button
        save_box = tk.Frame(fields, bg=BG_CARD)
        save_box.pack(side=flow_end, padx=(8 if not is_rtl else 0, 8 if is_rtl else 0), pady=(14, 0))
        CreditFlatButton(
            save_box,
            text=self.t("save_btn"),
            command=self._save_credit,
            bg=NAVY_DARK,
            fg="white",
            font=(FONT_FAMILY, 9, "bold"),
            padx=16,
            pady=7,
        ).pack()

        # Paid
        paid_box = tk.Frame(fields, bg=BG_CARD)
        paid_box.pack(side=flow_end, padx=5)
        tk.Label(paid_box, text=self.t("paid_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_paid = self._styled_entry(paid_box, width=10, justify="center")
        self.ent_paid.insert(0, "0")
        self.ent_paid.pack(ipady=5)

        # Total
        tot_box = tk.Frame(fields, bg=BG_CARD)
        tot_box.pack(side=flow_end, padx=5)
        tk.Label(tot_box, text=self.t("total_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_total = self._styled_entry(tot_box, width=11, justify="center")
        self.ent_total.pack(ipady=5)

        # Date
        date_box = tk.Frame(fields, bg=BG_CARD)
        date_box.pack(side=flow_end, padx=5)
        tk.Label(date_box, text=self.t("date_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_date = self._styled_entry(date_box, width=11, justify="center")
        self.ent_date.insert(0, date.today().isoformat())
        self.ent_date.pack(ipady=5)

        # Phone
        phone_box = tk.Frame(fields, bg=BG_CARD)
        phone_box.pack(side=flow_end, padx=5)
        tk.Label(phone_box, text=self.t("phone_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_phone = self._styled_entry(phone_box, width=13, justify="center")
        self.ent_phone.pack(ipady=5)

        # Description
        desc_box = tk.Frame(fields, bg=BG_CARD)
        desc_box.pack(side=flow_end, padx=5, fill="x", expand=True)
        tk.Label(desc_box, text=self.t("desc_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_desc = self._styled_entry(desc_box, width=18, justify=entry_justify)
        self.ent_desc.pack(fill="x", ipady=5)

        # Name
        name_box = tk.Frame(fields, bg=BG_CARD)
        name_box.pack(side=flow_start, fill="x", expand=True, padx=(0 if not is_rtl else 5, 5 if not is_rtl else 0))
        tk.Label(name_box, text=self.t("name_lbl"), bg=BG_CARD, fg=TEXT_MUTED, font=(FONT_FAMILY, 8)).pack(anchor=anchor_dir)
        self.ent_name = self._styled_entry(name_box, width=20, justify=entry_justify)
        self.ent_name.pack(fill="x", ipady=5)

        # Filter + Actions bar
        fbar = tk.Frame(self.shell, bg=BG_APP)
        fbar.pack(fill="x", pady=(0, 8))

        tk.Label(fbar, text=self.t("search_lbl"), bg=BG_APP, fg=TEXT_MUTED, font=(FONT_FAMILY, 9, "bold")).pack(
            side=flow_start, padx=(0 if not is_rtl else 6, 6 if not is_rtl else 0)
        )
        search_ent = self._styled_entry(fbar, width=22, justify=entry_justify, textvariable=self.search_var)
        search_ent.pack(side=flow_start, ipady=4, padx=(0 if not is_rtl else 10, 10 if not is_rtl else 0))
        search_ent.bind("<KeyRelease>", lambda e: self.refresh_data())

        self.filter_btns = {}
        for key, val in [("f_all", "all"), ("f_client", "client"), ("f_fourn", "fournisseur"), ("f_unpaid", "unpaid")]:
            b = CreditFlatButton(
                fbar,
                text=self.t(key),
                command=lambda v=val: self._set_filter(v),
                font=(FONT_FAMILY, 9, "bold"),
                padx=10,
                pady=4,
            )
            b.pack(side=flow_start, padx=3)
            self.filter_btns[val] = b
        self._update_filter_buttons()

        CreditFlatButton(
            fbar,
            text=self.t("del_btn"),
            command=self._delete_selected,
            bg=COLOR_BUY_BG,
            fg=COLOR_BUY,
            font=(FONT_FAMILY, 9, "bold"),
            highlightthickness=1,
            highlightbackground=COLOR_BUY_BORDER,
            padx=12,
            pady=4,
        ).pack(side=flow_end, padx=4)

        CreditFlatButton(
            fbar,
            text=self.t("pay_btn"),
            command=self._add_payment,
            bg=COLOR_SALE,
            fg="white",
            font=(FONT_FAMILY, 9, "bold"),
            padx=12,
            pady=4,
        ).pack(side=flow_end, padx=4)

        # Table
        table_card = tk.Frame(self.shell, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        cols = ("id", "date", "type", "name", "phone", "desc", "total", "paid", "rem")
        if is_rtl:
            cols = tuple(reversed(cols))

        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", style="Modern.Treeview")
        meta = {
            "id": ("#", 45, "center"),
            "date": (self.t("date_lbl"), 95, "center"),
            "type": (self.t("col_type"), 120, "center"),
            "name": (self.t("name_lbl"), 170, "w" if not is_rtl else "e"),
            "phone": (self.t("phone_lbl"), 110, "center"),
            "desc": (self.t("desc_lbl"), 180, "w" if not is_rtl else "e"),
            "total": (self.t("total_lbl"), 100, "center"),
            "paid": (self.t("paid_lbl"), 100, "center"),
            "rem": (self.t("col_rem"), 110, "center"),
        }
        for c in cols:
            lbl, w, anc = meta[c]
            self.tree.heading(c, text=lbl)
            self.tree.column(c, width=w, anchor=anc)

        self.tree.tag_configure("client", background=BLUE_SOFT, foreground=COLOR_BLUE_DARK)
        self.tree.tag_configure("fournisseur", background=COLOR_BUY_BG, foreground=COLOR_BUY)
        self.tree.tag_configure("paid_ok", background=COLOR_SALE_BG, foreground=COLOR_SALE)
        self.tree.bind("<Double-1>", lambda e: self._add_payment())
        self.tree.bind("<Delete>", lambda e: self._delete_selected())

        sb = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview, style="Modern.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _kpi_card(self, parent, title, col, bg, border, fg_title, fg_val, anchor_dir):
        card = tk.Frame(parent, bg=bg, highlightbackground=border, highlightthickness=1, padx=14, pady=8)
        card.grid(row=0, column=col, sticky="ew", padx=5)
        tk.Label(card, text=title, bg=bg, fg=fg_title, font=(FONT_FAMILY, 8, "bold")).pack(anchor=anchor_dir)
        lbl_val = tk.Label(card, text="0.00", bg=bg, fg=fg_val, font=(FONT_FAMILY, 14, "bold"))
        lbl_val.pack(anchor=anchor_dir, pady=(2, 0))
        return lbl_val

    def _set_party_type(self, val):
        self.party_type_var.set(val)
        self._update_party_buttons()

    def _update_party_buttons(self):
        if self.party_type_var.get() == "client":
            self.type_btns["client"].config(bg=COLOR_PRIMARY, fg="white")
            self.type_btns["fournisseur"].config(bg="#f1f5f9", fg=COLOR_BUY)
        else:
            self.type_btns["fournisseur"].config(bg=COLOR_BUY, fg="white")
            self.type_btns["client"].config(bg="#f1f5f9", fg=COLOR_PRIMARY)

    def _set_filter(self, val):
        self.filter_var.set(val)
        self._update_filter_buttons()
        self.refresh_data()

    def _update_filter_buttons(self):
        cur = self.filter_var.get()
        for val, btn in self.filter_btns.items():
            if cur == val:
                bg = COLOR_PRIMARY if val == "client" else (COLOR_BUY if val == "fournisseur" else (COLOR_VENTES if val == "unpaid" else NAVY_DARK))
                btn.config(bg=bg, fg="white", highlightthickness=0)
            else:
                btn.config(bg=BG_CARD, fg=TEXT_MAIN, highlightthickness=1, highlightbackground=BORDER_COLOR)

    def _save_credit(self):
        name = self.ent_name.get().strip()
        if not name:
            messagebox.showerror(self.t("err"), self.t("err_name"))
            return
        d_str = self.ent_date.get().strip()
        try:
            datetime.strptime(d_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(self.t("err"), self.t("err_date"))
            return
        try:
            total = float(self.ent_total.get().strip().replace(",", "."))
            paid = float((self.ent_paid.get().strip() or "0").replace(",", "."))
        except ValueError:
            messagebox.showerror(self.t("err"), self.t("err_nums"))
            return
        if total <= 0 or paid < 0:
            messagebox.showerror(self.t("err"), self.t("err_nums"))
            return
        if paid > total:
            messagebox.showerror(self.t("err"), self.t("err_overpay"))
            return

        with sqlite3.connect(self.db_path) as conn:
            p_type = self.party_type_var.get()
            desc = self.ent_desc.get().strip()
            conn.execute(
                """
                INSERT INTO credits (credit_date, party_type, party_name, phone, description, total_amount, paid_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (d_str, p_type, name, self.ent_phone.get().strip(), desc, total, paid),
            )
            if paid > 0:
                op_type = "sortie" if p_type == "client" else "entree"
                prefix = self.t("sync_client") if p_type == "client" else self.t("sync_fourn")
                item_lbl = f"{prefix}: {desc}" if desc else f"{prefix}: {name}"
                conn.execute(
                    "INSERT INTO operations (op_date, op_type, client_name, item_name, quantity, unit_price, total) VALUES (?, ?, ?, ?, 1, ?, ?)",
                    (d_str, op_type, name, item_lbl, paid, paid),
                )
            conn.commit()

        self.ent_name.delete(0, tk.END)
        self.ent_phone.delete(0, tk.END)
        self.ent_desc.delete(0, tk.END)
        self.ent_total.delete(0, tk.END)
        self.ent_paid.delete(0, tk.END)
        self.ent_paid.insert(0, "0")
        self.refresh_data()
        if self.on_sync is not None:
            self.on_sync()

    def _get_selected_id(self, item_iid) -> int:
        vals = self.tree.item(item_iid, "values")
        return int(vals[-1] if self.lang == "ar" else vals[0])

    def _add_payment(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning(self.t("warn"), self.t("select_row"))
            return
        cid = self._get_selected_id(sel[0])
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT party_type, party_name, description, total_amount, paid_amount FROM credits WHERE id = ?",
                (cid,),
            ).fetchone()
        if not row:
            return
        p_type, p_name, desc, total, paid = row
        rem = max(0.0, total - paid)
        if rem <= 0:
            messagebox.showinfo(self.t("done"), self.t("status_paid"))
            return

        amt_str = simpledialog.askstring(
            self.t("pay_title"),
            self.t("pay_prompt").format(rem=f"{rem:,.2f}"),
            initialvalue=f"{rem:.2f}",
            parent=self,
        )
        if amt_str is None:
            return
        try:
            amt = float(amt_str.strip().replace(",", "."))
        except ValueError:
            messagebox.showerror(self.t("err"), self.t("err_nums"))
            return
        if amt <= 0 or amt > rem + 0.001:
            messagebox.showerror(self.t("err"), self.t("err_overpay"))
            return

        new_paid = min(total, paid + amt)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE credits SET paid_amount = ? WHERE id = ?", (new_paid, cid))
            op_type = "sortie" if p_type == "client" else "entree"
            prefix = self.t("sync_client") if p_type == "client" else self.t("sync_fourn")
            item_lbl = f"{prefix}: {desc}" if desc else f"{prefix}: {p_name}"
            conn.execute(
                "INSERT INTO operations (op_date, op_type, client_name, item_name, quantity, unit_price, total) VALUES (?, ?, ?, ?, 1, ?, ?)",
                (date.today().isoformat(), op_type, p_name, item_lbl, amt, amt),
            )
            conn.commit()
        self.refresh_data()
        if self.on_sync is not None:
            self.on_sync()

    def _delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning(self.t("warn"), self.t("select_row"))
            return
        if not messagebox.askyesno(self.t("confirm"), self.t("confirm_del")):
            return
        if self.verify_pin_cb is not None and not self.verify_pin_cb():
            return

        ids = [self._get_selected_id(i) for i in sel]
        placeholders = ",".join("?" for _ in ids)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(f"DELETE FROM credits WHERE id IN ({placeholders})", ids)
            conn.commit()
        self.refresh_data()

    def refresh_data(self):
        with sqlite3.connect(self.db_path) as conn:
            c_rem, f_rem = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN party_type = 'client' THEN total_amount - paid_amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN party_type = 'fournisseur' THEN total_amount - paid_amount ELSE 0 END), 0)
                FROM credits
                """
            ).fetchone()

            conds = []
            params = []
            f_val = self.filter_var.get()
            if f_val in ("client", "fournisseur"):
                conds.append("party_type = ?")
                params.append(f_val)
            elif f_val == "unpaid":
                conds.append("(total_amount - paid_amount) > 0.001")

            q = self.search_var.get().strip()
            if q:
                conds.append("(party_name LIKE ? OR phone LIKE ? OR description LIKE ?)")
                params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

            where_sql = ("WHERE " + " AND ".join(conds)) if conds else ""
            rows = conn.execute(
                f"SELECT id, credit_date, party_type, party_name, phone, description, total_amount, paid_amount FROM credits {where_sql} ORDER BY credit_date DESC, id DESC",
                params,
            ).fetchall()

        self.lbl_kpi_client.config(text=f"{c_rem:,.2f}")
        self.lbl_kpi_fourn.config(text=f"{f_rem:,.2f}")
        net = c_rem - f_rem
        self.lbl_kpi_net.config(text=f"{net:,.2f}", fg=COLOR_SALE if net >= 0 else COLOR_BUY)

        for item in self.tree.get_children():
            self.tree.delete(item)

        is_rtl = self.lang == "ar"
        for cid, c_date, p_type, p_name, phone, desc, total, paid in rows:
            rem = max(0.0, total - paid)
            type_lbl = self.t("type_client") if p_type == "client" else self.t("type_fourn")
            rem_lbl = self.t("status_paid") if rem <= 0.001 else f"{rem:,.2f}"
            tag = "paid_ok" if rem <= 0.001 else p_type

            vals = (cid, c_date, type_lbl, p_name, phone, desc, f"{total:,.2f}", f"{paid:,.2f}", rem_lbl)
            if is_rtl:
                vals = tuple(reversed(vals))
            self.tree.insert("", "end", values=vals, tags=(tag,))

    def _export_csv(self):
        rows = self.tree.get_children()
        if not rows:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=f"credits_{date.today().isoformat()}.csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["#", "Date", "Type", "Nom", "Telephone", "Description", "Total", "Paye", "Reste"])
            for k in rows:
                v = list(self.tree.item(k, "values"))
                if self.lang == "ar":
                    v = list(reversed(v))
                w.writerow(v)
        messagebox.showinfo(self.t("done"), self.t("export_ok"))
