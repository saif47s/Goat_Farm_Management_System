"""
modules/profile_ui.py
-----------------------
Goat Profile module: Inventory & Lineage.

Fields: tag_number (PK), gender, breed, mother_id, father_id, source, dob
        (age auto-calculated from this), color, has_horns, status
"""

import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, insert_row, validate_date, validate_number, show_error,
    show_info, ask_yes_no, page_header, form_card, make_button, themed_date_entry
)
from modules.lineage_modal import GoatDetailModal

COMMON_BREEDS = ["Beetal", "Makhi Cheena", "Teddy", "Rajanpuri", "Kamori",
                  "Barbari", "Nachi", "Dera Din Panah", "Other"]


class ProfileFormModal(ctk.CTkToplevel):
    def __init__(self, master, parent_frame, selected_tag=None):
        super().__init__(master)
        self.parent_frame = parent_frame
        self.selected_tag = selected_tag

        self.title("New Goat Record" if not selected_tag else f"Edit Goat {selected_tag}")
        self.geometry("450x650")
        self.grab_set()  # Make it modal

        # Build form
        outer = form_card(self)
        outer.pack(fill="both", expand=True, padx=20, pady=20)
        
        form = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=6, pady=6)
        
        pad = {"padx": 16, "pady": (10, 0)}

        def field_label(text, required=False):
            ctk.CTkLabel(form, text=text + (" *" if required else ""),
                         font=theme.get_font("caption"), text_color=theme.c("text_muted")
                         ).pack(anchor="w", **pad)

        field_label("Tag Number / ID", required=True)
        self.tag_entry = ctk.CTkEntry(form, placeholder_text="e.g. G-001", height=34)
        self.tag_entry.pack(fill="x", padx=16)

        field_label("Gender", required=True)
        self.gender_menu = ctk.CTkOptionMenu(form, values=["Male", "Female"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"),
                                              command=lambda _: self._refresh_parent_dropdowns())
        self.gender_menu.pack(fill="x", padx=16)

        field_label("Breed / Nasal")
        self.breed_combo = ctk.CTkComboBox(form, values=COMMON_BREEDS, height=34,
                                            button_color=theme.c("primary"))
        self.breed_combo.set("Beetal")
        self.breed_combo.pack(fill="x", padx=16)

        field_label("Mother's Tag (optional)")
        self.mother_menu = ctk.CTkOptionMenu(form, values=["None"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.mother_menu.pack(fill="x", padx=16)

        field_label("Father's Tag (optional)")
        self.father_menu = ctk.CTkOptionMenu(form, values=["None"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.father_menu.pack(fill="x", padx=16)

        field_label("Source")
        self.source_menu = ctk.CTkOptionMenu(form, values=["Born on Farm", "Purchased"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.source_menu.pack(fill="x", padx=16)

        field_label("Date of Birth (YYYY-MM-DD)")
        self.dob_entry = themed_date_entry(form)
        self.dob_entry.pack(fill="x", padx=16)
        self.dob_entry.bind("<KeyRelease>", self._update_age_preview)

        field_label("Age (auto)")
        self.age_label = ctk.CTkLabel(form, text="—", font=theme.get_font("body_bold"),
                                       text_color=theme.c("accent"), anchor="w")
        self.age_label.pack(anchor="w", padx=16)

        field_label("Color")
        self.color_entry = ctk.CTkEntry(form, placeholder_text="e.g. White, Black spots", height=34)
        self.color_entry.pack(fill="x", padx=16)

        field_label("Horns")
        self.horns_menu = ctk.CTkOptionMenu(form, values=["Yes", "No", "Unknown"], height=34,
                                             fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.horns_menu.set("Unknown")
        self.horns_menu.pack(fill="x", padx=16)

        field_label("Status")
        self.status_menu = ctk.CTkOptionMenu(form, values=["Active", "Sold", "Dead"], height=34,
                                              fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.status_menu.pack(fill="x", padx=16)

        # Buttons
        btn_frame = ctk.CTkFrame(outer, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))
        
        save_btn = make_button(btn_frame, "Save", self._on_save)
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        cancel_btn = make_button(btn_frame, "Cancel", self.destroy, kind="secondary")
        cancel_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))

        self._refresh_parent_dropdowns()
        
        if self.selected_tag:
            self._load_data()

    def _refresh_parent_dropdowns(self):
        females = db_manager.get_goat_tags_by_gender("Female", status="Active")
        males = db_manager.get_goat_tags_by_gender("Male", status="Active")
        if self.selected_tag:
            females = [f for f in females if f != self.selected_tag]
            males = [m for m in males if m != self.selected_tag]
        self.mother_menu.configure(values=["None"] + females)
        self.father_menu.configure(values=["None"] + males)

    def _update_age_preview(self, event=None):
        dob = self.dob_entry.get().strip()
        if validate_date(dob, allow_blank=False):
            self.age_label.configure(text=db_manager.calculate_age(dob))
        else:
            self.age_label.configure(text="—")

    def _load_data(self):
        row = db_manager.fetch_one("SELECT * FROM goat_profile WHERE tag_number=?", (self.selected_tag,))
        if not row:
            return
        
        self.tag_entry.insert(0, row["tag_number"])
        self.tag_entry.configure(state="disabled")
        
        self.gender_menu.set(row["gender"])
        self.breed_combo.set(row["breed"] or "")
        self.mother_menu.set(row["mother_id"] or "None")
        self.father_menu.set(row["father_id"] or "None")
        self.source_menu.set(row["source"] or "Born on Farm")
        
        self.dob_entry.insert(0, row["dob"] or "")
        self._update_age_preview()
        
        self.color_entry.insert(0, row["color"] or "")
        self.horns_menu.set(row["has_horns"] or "Unknown")
        self.status_menu.set(row["status"])

    def _on_save(self):
        tag = self.tag_entry.get().strip()
        gender = self.gender_menu.get()
        breed = self.breed_combo.get().strip()
        mother = self.mother_menu.get()
        father = self.father_menu.get()
        source = self.source_menu.get()
        dob = self.dob_entry.get().strip()
        color = self.color_entry.get().strip()
        horns = self.horns_menu.get()
        status = self.status_menu.get()

        mother = None if mother == "None" else mother
        father = None if father == "None" else father

        if not tag:
            show_error("Validation Error", "Tag Number is required.")
            return
        if not validate_date(dob):
            show_error("Validation Error", "Date of Birth must be in YYYY-MM-DD format (or blank).")
            return

        if self.selected_tag:
            db_manager.execute_query(
                "UPDATE goat_profile SET gender=?, breed=?, mother_id=?, father_id=?, "
                "source=?, dob=?, color=?, has_horns=?, status=? WHERE tag_number=?",
                (gender, breed, mother, father, source, dob, color, horns, status, tag),
            )
            show_info("Updated", f"Goat '{tag}' updated successfully.")
        else:
            existing = db_manager.fetch_one("SELECT tag_number FROM goat_profile WHERE tag_number = ?", (tag,))
            if existing:
                show_error("Duplicate Tag", f"A goat with tag '{tag}' already exists.")
                return
            db_manager.execute_query(
                "INSERT INTO goat_profile (tag_number, gender, breed, mother_id, father_id, "
                "source, dob, color, has_horns, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (tag, gender, breed, mother, father, source, dob, color, horns, status),
            )
            show_info("Saved", f"Goat '{tag}' added successfully.")
            
        self.parent_frame.refresh()
        self.destroy()

class ProfileFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_tag = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "📋", "Goat Profile", "Inventory, lineage, and physical traits for every animal")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")
        
        # Action bar
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, padx=24, pady=(0, 10), sticky="ew")
        
        btn_new = make_button(action_bar, "➕ New Record", self._on_new_record)
        btn_new.pack(side="left", padx=(0, 10))
        btn_view = make_button(action_bar, "👁️ View Details", self._on_view_details, kind="primary")
        btn_view.pack(side="left", padx=(0, 10))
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
            ("tag", "Tag #", 80), ("gender", "Gender", 80), ("breed", "Breed", 100),
            ("mother", "Mother", 80), ("father", "Father", 80), ("source", "Source", 100),
            ("dob", "DOB", 90), ("age", "Age", 80), ("color", "Color", 90),
            ("horns", "Horns", 70), ("status", "Status", 80)
        ]
        self.card, self.tree = make_treeview(self, columns, height=15)
        self.card.grid(row=2, column=0, padx=24, pady=(0, 10), sticky="nsew")
        
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.grid(row=3, column=0, padx=24, pady=(0, 24), sticky="ew")
        self.lbl_count = ctk.CTkLabel(bottom_frame, text="Total Records: 0", font=theme.get_font("caption"), text_color=theme.c("text_muted"))
        self.lbl_count.pack(side="left")

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<Double-1>", self._on_double_click)

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.selected_tag = values[0]

    def _on_double_click(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        values = self.tree.item(item, "values")
        if values:
            GoatDetailModal(self, values[0])

    def _on_view_details(self):
        if not self.selected_tag:
            show_error("No Selection", "Select a goat from the table first.")
            return
        GoatDetailModal(self, self.selected_tag)

    def _on_new_record(self):
        ProfileFormModal(self.winfo_toplevel(), self)
        
    def _on_edit_record(self):
        if not self.selected_tag:
            show_error("No Selection", "Select a goat from the table first.")
            return
        ProfileFormModal(self.winfo_toplevel(), self, self.selected_tag)

    def delete_record(self):
        if not self.selected_tag:
            show_error("No Selection", "Select a goat from the table first.")
            return
        if not ask_yes_no("Confirm Delete",
                           f"Delete goat '{self.selected_tag}'? This will move it to the Recycle Bin."):
            return
        db_manager.execute_query("UPDATE goat_profile SET is_deleted=1 WHERE tag_number=?", (self.selected_tag,))
        show_info("Deleted", "Goat record moved to Recycle Bin.")
        self.selected_tag = None
        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
            
        search_term = self.search_var.get().strip()
        if search_term:
            terms = search_term.split()
            query_conditions = []
            params = []
            for term in terms:
                query_conditions.append("(tag_number LIKE ? OR breed LIKE ? OR LOWER(gender) = ? OR source LIKE ?)")
                like_term = f"%{term}%"
                params.extend([like_term, like_term, term.lower(), like_term])
            
            where_clause = " AND ".join(query_conditions)
            
            query = (
                "SELECT tag_number, gender, breed, mother_id, father_id, source, "
                "dob, color, has_horns, status FROM goat_profile "
                f"WHERE is_deleted=0 AND {where_clause} ORDER BY tag_number"
            )
            rows = db_manager.fetch_all(query, tuple(params))
        else:
            rows = db_manager.fetch_all(
                "SELECT tag_number, gender, breed, mother_id, father_id, source, "
                "dob, color, has_horns, status FROM goat_profile "
                "WHERE is_deleted=0 ORDER BY tag_number"
            )

        if hasattr(self, "lbl_count"):
            self.lbl_count.configure(text=f"Total Records Match: {len(rows)}")
        for i, r in enumerate(rows):
            insert_row(self.tree, (
                r["tag_number"], r["gender"], r["breed"] or "",
                r["mother_id"] or "-", r["father_id"] or "-",
                r["source"] or "-", r["dob"] or "",
                db_manager.calculate_age(r["dob"]),
                r["color"] or "-", r["has_horns"] or "Unknown", r["status"],
            ), i, status=r["status"])
