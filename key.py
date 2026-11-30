import csv
import ctypes
import hashlib
import os
import platform
import re
import sqlite3
import sys
import urllib.parse
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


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


DB_PATH = get_data_dir() / "clients_licenses.db"
APP_SECRET = "DzStock#2026!K9mP4xQ8@Prv"

BG_APP = "#f4f6f9"
BG_CARD = "#ffffff"
NAVY_DARK = "#132f53"
NAVY_HOVER = "#1e3a5f"
BLUE_SOFT = "#eff6ff"
BLUE_BORDER = "#bfdbfe"
BORDER_COLOR = "#e2e8f0"
INPUT_BORDER = "#cbd5e1"
TEXT_MAIN = "#0f172a"
TEXT_MUTED = "#64748b"
COLOR_SALE = "#059669"
COLOR_BUY = "#dc2626"
COLOR_BUY_BG = "#fef2f2"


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


def enable_high_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def generate_code(machine_id: str) -> str:
    clean_id = machine_id.strip().upper()
    raw = f"{APP_SECRET}:{clean_id}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest().upper()
    return f"{digest[:4]}-{digest[4:8]}-{digest[8:12]}"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                whatsapp TEXT,
                email TEXT,
                machine_id TEXT NOT NULL,
                activation_code TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


class KeygenApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Keygen & Gestion des Clients")
        self.geometry("1080x680")
        self.minsize(920, 600)
        self.configure(bg=BG_APP)

        self.search_var = tk.StringVar()
        self.current_code = ""

        self._setup_styles()
        self._build_ui()
        self.refresh_table()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Modern.Treeview",
            background=BG_CARD,
            foreground=TEXT_MAIN,
            fieldbackground=BG_CARD,
            rowheight=34,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure(
            "Modern.Treeview.Heading",
            background="#f8fafc",
            foreground=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(8, 8),
        )
        style.map("Modern.Treeview", background=[("selected", BLUE_SOFT)], foreground=[("selected", TEXT_MAIN)])
        style.configure(
            "Modern.Vertical.TScrollbar",
            gripcount=0,
            background="#cbd5e1",
            troughcolor="#f8fafc",
            bordercolor="#f8fafc",
            width=9,
        )

    def _styled_entry(self, parent, width=22, textvariable=None):
        return tk.Entry(
            parent,
            font=("Segoe UI", 10),
            width=width,
            textvariable=textvariable,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INPUT_BORDER,
            highlightcolor=NAVY_DARK,
            insertbackground=TEXT_MAIN,
        )

    def _build_ui(self):
        # En-tête
        header = tk.Frame(self, bg=NAVY_DARK, padx=22, pady=14)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Générateur de Licences & Suivi Clients",
            bg=NAVY_DARK,
            fg="white",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        self.lbl_count = tk.Label(
            header,
            text="0 clients",
            bg="#1e3a5f",
            fg="#cbd5e1",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=4,
        )
        self.lbl_count.pack(side="right")

        body = tk.Frame(self, bg=BG_APP, padx=20, pady=16)
        body.pack(fill="both", expand=True)

        # --- Carte Formulaire ---
        form_card = tk.Frame(
            body, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=18, pady=16
        )
        form_card.pack(fill="x", pady=(0, 14))

        tk.Label(
            form_card,
            text="Nouveau client / Générer une licence",
            bg=BG_CARD,
            fg=TEXT_MAIN,
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 12))

        grid = tk.Frame(form_card, bg=BG_CARD)
        grid.pack(fill="x")

        fields = [
            ("Nom du client *", "entry_name", 0),
            ("N° WhatsApp", "entry_whatsapp", 1),
            ("Email", "entry_email", 2),
            ("ID Machine *", "entry_machine", 3),
        ]
        for label, attr, col in fields:
            box = tk.Frame(grid, bg=BG_CARD)
            box.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 10, 0))
            grid.columnconfigure(col, weight=1)
            tk.Label(box, text=label, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(
                anchor="w", pady=(0, 4)
            )
            ent = self._styled_entry(box)
            ent.pack(fill="x", ipady=6)
            ent.bind("<Return>", lambda e: self.generate_and_save())
            setattr(self, attr, ent)

        # Zone résultat + boutons
        action_row = tk.Frame(form_card, bg=BG_CARD)
        action_row.pack(fill="x", pady=(14, 0))

        btn_gen = FlatButton(
            action_row,
            text="Générer & Enregistrer",
            command=self.generate_and_save,
            bg=NAVY_DARK,
            fg="white",
            activebackground=NAVY_HOVER,
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=18,
            pady=7,
            cursor="hand2",
        )
        btn_gen.pack(side="left")

        result_box = tk.Frame(
            action_row, bg=BLUE_SOFT, highlightbackground=BLUE_BORDER, highlightthickness=1, padx=14, pady=5
        )
        result_box.pack(side="left", padx=14)

        tk.Label(result_box, text="Code :", bg=BLUE_SOFT, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold")).pack(
            side="left", padx=(0, 8)
        )
        self.lbl_code = tk.Label(
            result_box, text="---- ---- ----", bg=BLUE_SOFT, fg=NAVY_DARK, font=("Segoe UI", 12, "bold")
        )
        self.lbl_code.pack(side="left")

        FlatButton(
            action_row,
            text="Copier le code",
            command=self.copy_current_code,
            bg=BG_CARD,
            fg=NAVY_DARK,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

        FlatButton(
            action_row,
            text="Envoyer WhatsApp",
            command=self.send_whatsapp,
            bg="#ecfdf5",
            fg=COLOR_SALE,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground="#a7f3d0",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left")

        FlatButton(
            action_row,
            text="Vider",
            command=self.clear_form,
            bg="#f1f5f9",
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

        # --- Barre de recherche & actions tableau ---
        bar = tk.Frame(body, bg=BG_APP)
        bar.pack(fill="x", pady=(0, 8))

        tk.Label(bar, text="Rechercher :", bg=BG_APP, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold")).pack(
            side="left", padx=(0, 6)
        )
        ent_search = self._styled_entry(bar, width=32, textvariable=self.search_var)
        ent_search.pack(side="left", ipady=5)
        ent_search.bind("<KeyRelease>", lambda e: self.refresh_table())

        FlatButton(
            bar,
            text="Supprimer",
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
        ).pack(side="right")

        FlatButton(
            bar,
            text="Exporter CSV",
            command=self.export_csv,
            bg=BG_CARD,
            fg=TEXT_MAIN,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=(0, 8))

        # --- Tableau des clients ---
        table_card = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        table_card.pack(fill="both", expand=True)

        cols = ("id", "name", "whatsapp", "email", "machine_id", "code", "date")
        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", style="Modern.Treeview")

        headers = {
            "id": "#",
            "name": "Nom du client",
            "whatsapp": "WhatsApp",
            "email": "Email",
            "machine_id": "ID Machine",
            "code": "Code d'activation",
            "date": "Date",
        }
        widths = {"id": 45, "name": 190, "whatsapp": 130, "email": 180, "machine_id": 120, "code": 145, "date": 130}
        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="center")

        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Delete>", lambda e: self.delete_selected())

        sb = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview, style="Modern.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def generate_and_save(self):
        name = self.entry_name.get().strip()
        whatsapp = self.entry_whatsapp.get().strip()
        email = self.entry_email.get().strip()
        machine_id = self.entry_machine.get().strip().upper()

        if not name:
            messagebox.showerror("Erreur", "Veuillez saisir le nom du client.")
            return
        if not machine_id:
            messagebox.showerror("Erreur", "Veuillez saisir l'ID Machine.")
            return

        code = generate_code(machine_id)
        self.current_code = code
        self.lbl_code.config(text=code)

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO clients (client_name, whatsapp, email, machine_id, activation_code, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name, whatsapp, email, machine_id, code, now_str),
            )
            conn.commit()

        self.refresh_table()

    def copy_current_code(self):
        if not self.current_code:
            messagebox.showwarning("Attention", "Aucun code à copier.")
            return
        self.clipboard_clear()
        self.clipboard_append(self.current_code)
        messagebox.showinfo("Copié", f"Code copié : {self.current_code}")

    def send_whatsapp(self):
        if not self.current_code:
            messagebox.showwarning("Attention", "Générez ou sélectionnez d'abord un code.")
            return
        phone = re.sub(r"[^\d]", "", self.entry_whatsapp.get().strip())
        if not phone:
            messagebox.showwarning("Attention", "Veuillez saisir un numéro WhatsApp.")
            return
        if phone.startswith("0"):
            phone = "213" + phone[1:]
        msg = urllib.parse.quote(
            f"Bonjour {self.entry_name.get().strip()},\nVoici votre code d'activation : {self.current_code}"
        )
        webbrowser.open(f"https://wa.me/{phone}?text={msg}")

    def clear_form(self):
        for ent in (self.entry_name, self.entry_whatsapp, self.entry_email, self.entry_machine):
            ent.delete(0, tk.END)
        self.current_code = ""
        self.lbl_code.config(text="---- ---- ----")
        self.entry_name.focus_set()

    def _on_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        _, name, whatsapp, email, machine_id, code, _ = self.tree.item(sel[0], "values")
        self.clear_form()
        self.entry_name.insert(0, name)
        self.entry_whatsapp.insert(0, whatsapp)
        self.entry_email.insert(0, email)
        self.entry_machine.insert(0, machine_id)
        self.current_code = code
        self.lbl_code.config(text=code)

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        ids = [self.tree.item(i, "values")[0] for i in sel]
        if messagebox.askyesno("Confirmation", f"Supprimer {len(ids)} client(s) sélectionné(s) ?"):
            placeholders = ",".join("?" for _ in ids)
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(f"DELETE FROM clients WHERE id IN ({placeholders})", ids)
                conn.commit()
            self.refresh_table()

    def refresh_table(self):
        q = self.search_var.get().strip()
        sql = "SELECT id, client_name, whatsapp, email, machine_id, activation_code, created_at FROM clients"
        params = ()
        if q:
            like = f"%{q}%"
            sql += " WHERE client_name LIKE ? OR whatsapp LIKE ? OR email LIKE ? OR machine_id LIKE ?"
            params = (like, like, like, like)
        sql += " ORDER BY id DESC"

        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(sql, params).fetchall()

        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in rows:
            self.tree.insert("", "end", values=r)

        self.lbl_count.config(text=f"{len(rows)} client(s)")

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Exporter la liste des clients",
            defaultextension=".csv",
            initialfile="clients_licenses.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["#", "Nom", "WhatsApp", "Email", "ID Machine", "Code d'activation", "Date"])
            for k in self.tree.get_children(""):
                writer.writerow(self.tree.item(k, "values"))
        messagebox.showinfo("Succès", "Liste exportée avec succès.")


if __name__ == "__main__":
    enable_high_dpi()
    init_db()
    app = KeygenApp()
    app.mainloop()