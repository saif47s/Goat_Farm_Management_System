"""
modules/finance_ui.py
-----------------------
Finance & Expense Tracking module.

Fields: transaction_id (PK auto), date, type, category, amount, description
"""

import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, insert_row, validate_date, validate_number, show_error,
    show_info, ask_yes_no, today_str, page_header, form_card, make_button,
    themed_date_entry
)

CATEGORY_SUGGESTIONS = {
    "Income": ["Sale", "Milk Sale", "Manure Sale", "Other Income"],
    "Expense": ["Feed", "Medicine", "Labor", "Transport", "Equipment", "Other Expense"],
}


class FinanceFormModal(ctk.CTkToplevel):
    def __init__(self, master, parent_frame, selected_id=None):
        super().__init__(master)
        self.parent_frame = parent_frame
        self.selected_id = selected_id

        self.title("New Transaction" if not selected_id else f"Edit Transaction #{selected_id}")
        self.geometry("450x550")
        self.grab_set()

        outer = form_card(self)
        outer.pack(fill="both", expand=True, padx=20, pady=20)
        
        form = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=6, pady=6)
        
        pad = {"padx": 16, "pady": (10, 0)}

        def field_label(text, required=False):
            ctk.CTkLabel(form, text=text + (" *" if required else ""),
                         font=theme.get_font("caption"), text_color=theme.c("text_muted")
                         ).pack(anchor="w", **pad)

        field_label("Date (YYYY-MM-DD)", required=True)
        self.date_entry = themed_date_entry(form)
        self.date_entry.pack(fill="x", padx=16)

        field_label("Type", required=True)
        self.type_menu = ctk.CTkOptionMenu(form, values=["Income", "Expense"], height=34,
                                            fg_color=theme.c("primary"), button_color=theme.c("primary_hover"),
                                            command=self._update_category_suggestions)
        self.type_menu.pack(fill="x", padx=16)

        field_label("Category")
        self.category_menu = ctk.CTkOptionMenu(form, values=CATEGORY_SUGGESTIONS["Income"], height=34,
                                                fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.category_menu.pack(fill="x", padx=16)

        active_goats = [r["tag_number"] for r in db_manager.fetch_all("SELECT tag_number FROM goat_profile WHERE is_deleted=0 AND status='Active' ORDER BY tag_number")]
        field_label("Goat ID (For Sale)")
        self.goat_menu = ctk.CTkOptionMenu(form, values=["None"] + active_goats, height=34,
                                                fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.goat_menu.pack(fill="x", padx=16)

        field_label("Amount", required=True)
        self.amount_entry = ctk.CTkEntry(form, placeholder_text="0.00", height=34)
        self.amount_entry.pack(fill="x", padx=16)

        field_label("Description")
        self.description_entry = ctk.CTkEntry(form, placeholder_text="optional notes", height=34)
        self.description_entry.pack(fill="x", padx=16)

        btn_frame = ctk.CTkFrame(outer, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))
        
        save_btn = make_button(btn_frame, "Save", self._on_save)
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        cancel_btn = make_button(btn_frame, "Cancel", self.destroy, kind="secondary")
        cancel_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))

        if self.selected_id:
            self._load_data()
        else:
            self.date_entry.insert(0, today_str())

    def _update_category_suggestions(self, type_value):
        self.category_menu.configure(values=CATEGORY_SUGGESTIONS.get(type_value, []))
        self.category_menu.set(CATEGORY_SUGGESTIONS.get(type_value, [""])[0])

    def _load_data(self):
        row = db_manager.fetch_one("SELECT * FROM finance_record WHERE transaction_id=?", (self.selected_id,))
        if not row:
            return
            
        self.date_entry.insert(0, row["date"])
        self.type_menu.set(row["type"])
        self._update_category_suggestions(row["type"])
        if row["category"] and row["category"] not in self.category_menu.cget("values"):
            self.category_menu.configure(values=list(self.category_menu.cget("values")) + [row["category"]])
        self.category_menu.set(row["category"])
        self.amount_entry.insert(0, str(row["amount"]))
        self.description_entry.insert(0, row["description"] or "")

    def _on_save(self):
        date = self.date_entry.get().strip()
        type_ = self.type_menu.get()
        category = self.category_menu.get()
        amount = self.amount_entry.get().strip()
        description = self.description_entry.get().strip()

        if not validate_date(date, allow_blank=False):
            show_error("Validation Error", "Date is required in YYYY-MM-DD format.")
            return
        if not amount or not validate_number(amount, allow_blank=False):
            show_error("Validation Error", "Amount is required and must be a number.")
            return

        goat_id = self.goat_menu.get()
        if type_ == "Income" and category == "Sale" and goat_id != "None":
            # Append goat info to description
            prefix = f"[Goat Sold: {goat_id}]"
            description = f"{prefix} {description}".strip()
            
            # Update Goat Profile status to 'Sold'
            db_manager.execute_query(
                "UPDATE goat_profile SET status='Sold' WHERE tag_number=?",
                (goat_id,)
            )

        if self.selected_id:
            db_manager.execute_query(
                "UPDATE finance_record SET date=?, type=?, category=?, amount=?, description=? "
                "WHERE transaction_id=?",
                (date, type_, category, float(amount), description, self.selected_id),
            )
            show_info("Updated", "Transaction updated successfully.")
        else:
            db_manager.execute_query(
                "INSERT INTO finance_record (date, type, category, amount, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (date, type_, category, float(amount), description),
            )
            show_info("Saved", "Transaction added successfully.")
            
        self.parent_frame.refresh()
        self.destroy()

class FinanceFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "💰", "Finance & Expense Tracking",
                              "Log income and expenses and see this month's net at a glance")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, padx=24, pady=(0, 10), sticky="ew")
        
        btn_new = make_button(action_bar, "➕ New Record", self._on_new_record)
        btn_new.pack(side="left", padx=(0, 10))
        btn_edit = make_button(action_bar, "✏️ Edit Record", self._on_edit_record, kind="secondary")
        btn_edit.pack(side="left", padx=(0, 10))
        btn_del = make_button(action_bar, "🗑️ Delete", self.delete_record, kind="danger")
        btn_del.pack(side="left")

        summary = ctk.CTkFrame(self, corner_radius=12, fg_color=theme.c("surface_alt"))
        summary.grid(row=0, column=0, sticky="e", padx=24, pady=24)
        summary.grid_columnconfigure((0, 1, 2), weight=1)

        self.income_val = self._summary_col(summary, 0, "Income (Month)", "success")
        self.expense_val = self._summary_col(summary, 1, "Expense (Month)", "danger")
        self.net_val = self._summary_col(summary, 2, "Net (Month)", "primary")

        self._build_table()
        self.refresh()

    def _summary_col(self, parent, col, label, color_key):
        ctk.CTkLabel(parent, text=label, font=theme.get_font("caption"),
                     text_color=theme.c("text_muted")).grid(row=0, column=col, sticky="w",
                                                             padx=14, pady=(10, 0))
        val = ctk.CTkLabel(parent, text="0.00", font=theme.get_font("body_bold"),
                            text_color=theme.c(color_key))
        val.grid(row=1, column=col, sticky="w", padx=14, pady=(0, 10))
        return val

    def _build_table(self):
        columns = [
            ("id", "ID", 50),
            ("date", "Date", 120),
            ("type", "Type", 90),
            ("category", "Category", 130),
            ("amount", "Amount", 110),
            ("description", "Description", 250),
        ]
        self.card, self.tree = make_treeview(self, columns, height=18)
        self.card.grid(row=3, column=0, padx=24, pady=(0, 24), sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def refresh(self):
        self._load_table()
        self._update_summary()

    def _load_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = db_manager.fetch_all("SELECT * FROM finance_record WHERE is_deleted=0 ORDER BY date DESC, transaction_id DESC")
        for i, r in enumerate(rows):
            insert_row(self.tree, (
                r["transaction_id"], r["date"], r["type"], r["category"] or "",
                f"{r['amount']:.2f}", r["description"] or "",
            ), i, status=r["type"])

    def _update_summary(self):
        income, expense = db_manager.get_month_income_expense()
        net = income - expense
        self.income_val.configure(text=f"{income:,.2f}")
        self.expense_val.configure(text=f"{expense:,.2f}")
        self.net_val.configure(text=f"{net:,.2f}")

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.selected_id = values[0]

    def _on_new_record(self):
        FinanceFormModal(self.winfo_toplevel(), self)
        
    def _on_edit_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a transaction from the table first.")
            return
        FinanceFormModal(self.winfo_toplevel(), self, self.selected_id)

    def delete_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a transaction from the table first.")
            return
        if not ask_yes_no("Confirm Delete", "Delete this transaction? It will be moved to the Recycle Bin."):
            return
        db_manager.execute_query("UPDATE finance_record SET is_deleted=1 WHERE transaction_id=?", (self.selected_id,))
        show_info("Deleted", "Transaction moved to Recycle Bin.")
        self.selected_id = None
        self.refresh()
