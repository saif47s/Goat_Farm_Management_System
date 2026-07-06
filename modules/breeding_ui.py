"""
modules/breeding_ui.py
-----------------------
Breeding & Pregnancy module.

Fields: breeding_id (PK auto), female_id (FK), male_id (FK), mating_date,
        expected_delivery (auto = mating_date + 150 days), status, kids_born
"""

import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, insert_row, validate_date, validate_number, show_error,
    show_info, ask_yes_no, today_str, page_header, form_card, make_button, themed_date_entry,
)


class BreedingFormModal(ctk.CTkToplevel):
    def __init__(self, master, parent_frame, selected_id=None):
        super().__init__(master)
        self.parent_frame = parent_frame
        self.selected_id = selected_id

        self.title("New Breeding Record" if not selected_id else f"Edit Record #{selected_id}")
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

        field_label("Female (Doe)", required=True)
        self.female_menu = ctk.CTkOptionMenu(form, values=["None"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.female_menu.pack(fill="x", padx=16)

        field_label("Male (Buck)")
        self.male_menu = ctk.CTkOptionMenu(form, values=["None"], height=34,
                                            fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.male_menu.pack(fill="x", padx=16)

        field_label("Mating Date (YYYY-MM-DD)", required=True)
        self.mating_date_entry = themed_date_entry(form)
        self.mating_date_entry.pack(fill="x", padx=16)
        self.mating_date_entry.bind("<FocusOut>", self._auto_calc_delivery)
        self.mating_date_entry.bind("<Return>", self._auto_calc_delivery)
        self.mating_date_entry.bind("<KeyRelease>", self._auto_calc_delivery)
        self.mating_date_entry.bind("<<DateEntrySelected>>", self._auto_calc_delivery)

        field_label("Status")
        self.status_menu = ctk.CTkOptionMenu(form, values=["Pregnant", "Delivered", "Failed"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.status_menu.pack(fill="x", padx=16)

        field_label("Expected Delivery")
        self.expected_date_entry = themed_date_entry(form)
        self.expected_date_entry.pack(fill="x", padx=16)

        field_label("Kids Born")
        self.kids_entry = ctk.CTkEntry(form, placeholder_text="0", height=34)
        self.kids_entry.pack(fill="x", padx=16)

        btn_frame = ctk.CTkFrame(outer, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))
        
        save_btn = make_button(btn_frame, "Save", self._on_save)
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        cancel_btn = make_button(btn_frame, "Cancel", self.destroy, kind="secondary")
        cancel_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))

        females = db_manager.get_goat_tags_by_gender("Female", status="Active")
        males = db_manager.get_goat_tags_by_gender("Male", status="Active")
        self.female_menu.configure(values=females if females else ["None"])
        self.male_menu.configure(values=["None"] + males)
        if females:
            self.female_menu.set(females[0])
            
        if self.selected_id:
            self._load_data()

    def _auto_calc_delivery(self, event=None):
        mating_date = self.mating_date_entry.get().strip()
        self.expected_date_entry.delete(0, "end")
        if validate_date(mating_date, allow_blank=False):
            expected = db_manager.calculate_expected_delivery(mating_date)
            self.expected_date_entry.insert(0, expected)

    def _load_data(self):
        row = db_manager.fetch_one("SELECT * FROM breeding_record WHERE breeding_id=?", (self.selected_id,))
        if not row:
            return
            
        if row["female_id"] in self.female_menu.cget("values"):
            self.female_menu.set(row["female_id"])
            
        male_val = row["male_id"] if row["male_id"] else "None"
        if male_val in self.male_menu.cget("values"):
            self.male_menu.set(male_val)

        self.mating_date_entry.insert(0, row["mating_date"] or "")
        self.expected_date_entry.insert(0, row["expected_delivery"] or "")
        self.status_menu.set(row["status"])
        self.kids_entry.insert(0, str(row["kids_born"] or "0"))

    def _on_save(self):
        female = self.female_menu.get()
        male = self.male_menu.get()
        male = None if male == "None" else male
        mating_date = self.mating_date_entry.get().strip()
        expected_date = self.expected_date_entry.get().strip()
        status = self.status_menu.get()
        kids = self.kids_entry.get().strip() or "0"

        if not female or female == "None":
            show_error("Validation Error", "Please select a female goat (add one in Goat Profile first).")
            return
        if not validate_date(mating_date, allow_blank=False):
            show_error("Validation Error", "Mating Date is required in YYYY-MM-DD format.")
            return
        if not validate_number(kids):
            show_error("Validation Error", "Kids Born must be a number.")
            return

        if expected_date and validate_date(expected_date):
            expected = expected_date
        else:
            expected = db_manager.calculate_expected_delivery(mating_date)

        if self.selected_id:
            db_manager.execute_query(
                "UPDATE breeding_record SET female_id=?, male_id=?, mating_date=?, "
                "expected_delivery=?, status=?, kids_born=? WHERE breeding_id=?",
                (female, male, mating_date, expected, status, int(float(kids)), self.selected_id),
            )
            show_info("Updated", "Breeding record updated successfully.")
        else:
            db_manager.execute_query(
                "INSERT INTO breeding_record (female_id, male_id, mating_date, "
                "expected_delivery, status, kids_born) VALUES (?, ?, ?, ?, ?, ?)",
                (female, male, mating_date, expected, status, int(float(kids))),
            )
            show_info("Saved", "Breeding record added successfully.")
            
        self.parent_frame.refresh()
        self.destroy()


class BreedingFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "❤️", "Breeding & Pregnancy",
                              "Track matings, expected kidding dates, and outcomes")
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
            ("female", "Female", 100),
            ("male", "Male", 100),
            ("mating", "Mating Date", 120),
            ("expected", "Expected Delivery", 140),
            ("status", "Status", 100),
            ("kids", "Kids Born", 90),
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
                "SELECT * FROM breeding_record WHERE is_deleted = 0 "
                "AND (female_id LIKE ? OR male_id LIKE ?) "
                "ORDER BY COALESCE(expected_delivery, '9999-99-99')"
            )
            rows = db_manager.fetch_all(query, (f"%{search_term}%", f"%{search_term}%"))
        else:
            rows = db_manager.fetch_all(
                "SELECT * FROM breeding_record WHERE is_deleted = 0 ORDER BY "
                "COALESCE(expected_delivery, '9999-99-99')"
            )
        for i, r in enumerate(rows):
            insert_row(self.tree, (
                r["breeding_id"], r["female_id"], r["male_id"] or "-",
                r["mating_date"] or "", r["expected_delivery"] or "-",
                r["status"], r["kids_born"] or 0,
            ), i, status=r["status"])

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.selected_id = values[0]

    def _on_new_record(self):
        BreedingFormModal(self.winfo_toplevel(), self)
        
    def _on_edit_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a record from the table first.")
            return
        BreedingFormModal(self.winfo_toplevel(), self, self.selected_id)

    def delete_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select a record from the table first.")
            return
        if not ask_yes_no("Confirm Delete", "Delete this breeding record? It will be moved to the Recycle Bin."):
            return
        db_manager.execute_query("UPDATE breeding_record SET is_deleted=1 WHERE breeding_id=?", (self.selected_id,))
        show_info("Deleted", "Breeding record moved to Recycle Bin.")
        self.selected_id = None
        self.refresh()
