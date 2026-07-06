"""
modules/health_ui.py
-----------------------
Health & Medical Record module.

Fields: record_id (PK auto), goat_id (FK), record_type, medicine_name,
        administered_date, next_due_date, cost
"""

import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, insert_row, validate_date, validate_number, show_error,
    show_info, ask_yes_no, today_str, page_header, form_card, make_button,
    themed_date_entry
)


class HealthFormModal(ctk.CTkToplevel):
    def __init__(self, master, parent_frame, selected_id=None):
        super().__init__(master)
        self.parent_frame = parent_frame
        self.selected_id = selected_id

        self.title("New Health Record" if not selected_id else f"Edit Record #{selected_id}")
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

        field_label("Goat", required=True)
        self.goat_menu = ctk.CTkOptionMenu(form, values=["None"], height=34,
                                            fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.goat_menu.pack(fill="x", padx=16)

        field_label("Record Type", required=True)
        self.type_menu = ctk.CTkOptionMenu(form, values=["Vaccine", "Deworming", "Illness"], height=34,
                                            fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.type_menu.pack(fill="x", padx=16)

        field_label("Medicine Name")
        self.medicine_entry = ctk.CTkEntry(form, placeholder_text="e.g. PPR Vaccine", height=34)
        self.medicine_entry.pack(fill="x", padx=16)

        field_label("Administered Date (YYYY-MM-DD)", required=True)
        self.admin_date_entry = themed_date_entry(form)
        self.admin_date_entry.pack(fill="x", padx=16)

        field_label("Next Due Date (YYYY-MM-DD)")
        self.next_due_entry = themed_date_entry(form)
        self.next_due_entry.pack(fill="x", padx=16)

        field_label("Cost")
        self.cost_entry = ctk.CTkEntry(form, placeholder_text="0.00", height=34)
        self.cost_entry.pack(fill="x", padx=16)

        btn_frame = ctk.CTkFrame(outer, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))
        
        save_btn = make_button(btn_frame, "Save", self._on_save)
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        cancel_btn = make_button(btn_frame, "Cancel", self.destroy, kind="secondary")
        cancel_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))

        goats = db_manager.get_all_goat_tags()
        self.goat_menu.configure(values=goats if goats else ["None"])
        if goats:
            self.goat_menu.set(goats[0])

        if self.selected_id:
            self._load_data()

    def _load_data(self):
        row = db_manager.fetch_one("SELECT * FROM health_record WHERE record_id=?", (self.selected_id,))
        if not row:
            return
        
        if row["goat_id"] in self.goat_menu.cget("values"):
            self.goat_menu.set(row["goat_id"])
        self.type_menu.set(row["record_type"])
        self.medicine_entry.insert(0, row["medicine_name"] or "")
        self.admin_date_entry.insert(0, row["administered_date"] or "")
        self.next_due_entry.insert(0, row["next_due_date"] or "")
        self.cost_entry.insert(0, str(row["cost"]))

    def _on_save(self):
        goat_id = self.goat_menu.get()
        record_type = self.type_menu.get()
        medicine = self.medicine_entry.get().strip()
        admin_date = self.admin_date_entry.get().strip()
        next_due = self.next_due_entry.get().strip()
        cost = self.cost_entry.get().strip() or "0"

        if not goat_id or goat_id == "None":
            show_error("Validation Error", "Please select a goat (add one in Goat Profile first).")
            return
        if not validate_date(admin_date) or not validate_date(next_due):
            show_error("Validation Error", "Dates must be in YYYY-MM-DD format (or blank).")
            return
        if not validate_number(cost):
            show_error("Validation Error", "Cost must be a number.")
            return

        if self.selected_id:
            db_manager.execute_query(
                "UPDATE health_record SET goat_id=?, record_type=?, medicine_name=?, "
                "administered_date=?, next_due_date=?, cost=? WHERE record_id=?",
                (goat_id, record_type, medicine, admin_date, next_due, float(cost), self.selected_id),
            )
            show_info("Updated", "Health record updated successfully.")
        else:
            db_manager.execute_query(
                "INSERT INTO health_record (goat_id, record_type, medicine_name, "
                "administered_date, next_due_date, cost) VALUES (?, ?, ?, ?, ?, ?)",
                (goat_id, record_type, medicine, admin_date, next_due, float(cost)),
            )
            show_info("Saved", "Health record added successfully.")
            
        self.parent_frame.refresh()
        self.destroy()

class HealthFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "💉", "Health & Medical Records",
                              "Vaccines, deworming, and illness history — with due-date tracking")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, padx=24, pady=(0, 10), sticky="ew")
        
        btn_new = make_button(action_bar, "➕ New Record", self._on_new_record)
        btn_new.pack(side="left", padx=(0, 10))
        btn_edit = make_button(action_bar, "✏️ Edit Record", self._on_edit_record, kind="secondary")
        btn_edit.pack(side="left", padx=(0, 10))
        btn_del = make_button(action_bar, "🗑️ Delete", self.delete_record, kind="danger")
        btn_del.pack(side="left", padx=(0, 20))

        # Search bar
        self.search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(action_bar, textvariable=self.search_var, placeholder_text="Search Goat ID...", width=150)
        search_entry.pack(side="left", padx=(0, 10))
        btn_search = make_button(action_bar, "🔍 Search", self.refresh, kind="primary")
        btn_search.pack(side="left")

        self._build_table()
        self.refresh()

    def _build_table(self):
        columns = [
            ("id", "ID", 50),
            ("goat", "Goat", 90),
            ("type", "Type", 110),
            ("medicine", "Medicine", 160),
            ("admin", "Administered", 120),
            ("due", "Next Due", 120),
            ("cost", "Cost", 90),
        ]
        self.card, self.tree = make_treeview(self, columns, height=18)
        self.card.grid(row=2, column=0, padx=24, pady=(0, 24), sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
            
        search_term = self.search_var.get().strip()
        if search_term:
            query = (
                "SELECT * FROM health_record WHERE is_deleted = 0 AND goat_id LIKE ? "
                "ORDER BY COALESCE(next_due_date, '9999-99-99'), administered_date"
            )
            rows = db_manager.fetch_all(query, (f"%{search_term}%",))
        else:
            rows = db_manager.fetch_all(
                "SELECT * FROM health_record WHERE is_deleted = 0 ORDER BY "
                "COALESCE(next_due_date, '9999-99-99'), administered_date"
            )
        for i, r in enumerate(rows):
            insert_row(self.tree, (
                r["record_id"], r["goat_id"], r["record_type"],
                r["medicine_name"] or "", r["administered_date"] or "",
                r["next_due_date"] or "-", f"{r['cost']:.2f}",
            ), i, status=r["record_type"])

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.selected_id = values[0]

    def _on_new_record(self):
        HealthFormModal(self.winfo_toplevel(), self)
        
    def _on_edit_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a record from the table first.")
            return
        HealthFormModal(self.winfo_toplevel(), self, self.selected_id)

    def delete_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a record from the table first.")
            return
        if not ask_yes_no("Confirm Delete", "Delete this health record? It will be moved to the Recycle Bin."):
            return
        db_manager.execute_query("UPDATE health_record SET is_deleted=1 WHERE record_id=?", (self.selected_id,))
        show_info("Deleted", "Health record moved to Recycle Bin.")
        self.selected_id = None
        self.refresh()
