"""
modules/feed_ui.py
-----------------------
Feed & Inventory module.

Fields: item_id (PK auto), item_name, quantity_added, date_added,
        daily_usage, current_stock (auto-calculated)
"""

import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, validate_date, validate_number, show_error, show_info,
    ask_yes_no, today_str, page_header, form_card, make_button, themed_date_entry
)


class FeedFormModal(ctk.CTkToplevel):
    def __init__(self, master, parent_frame, selected_id=None):
        super().__init__(master)
        self.parent_frame = parent_frame
        self.selected_id = selected_id

        self.title("New Feed Record" if not selected_id else f"Edit Feed Item #{selected_id}")
        self.geometry("450x500")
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

        field_label("Item Name", required=True)
        self.name_entry = ctk.CTkEntry(form, placeholder_text="e.g. Wheat Straw", height=34)
        self.name_entry.pack(fill="x", padx=16)

        field_label("Quantity Added (KG)", required=True)
        self.qty_entry = ctk.CTkEntry(form, placeholder_text="e.g. 500", height=34)
        self.qty_entry.pack(fill="x", padx=16)

        field_label("Date Added (YYYY-MM-DD)")
        self.date_entry = themed_date_entry(form)
        self.date_entry.pack(fill="x", padx=16)

        field_label("Daily Usage (KG)")
        self.usage_entry = ctk.CTkEntry(form, placeholder_text="e.g. 10", height=34)
        self.usage_entry.pack(fill="x", padx=16)

        info_label = ctk.CTkLabel(
            form,
            text="Current stock is auto-calculated:\nQty Added − (Daily Usage × Days Elapsed)",
            font=theme.get_font("caption"), text_color=theme.c("text_muted"), justify="left",
        )
        info_label.pack(anchor="w", padx=16, pady=(12, 0))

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

    def _load_data(self):
        row = db_manager.fetch_one("SELECT * FROM feed_inventory WHERE item_id=?", (self.selected_id,))
        if not row:
            return
            
        self.name_entry.insert(0, row["item_name"])
        self.qty_entry.insert(0, str(row["quantity_added"]))
        self.date_entry.insert(0, row["date_added"] or "")
        self.usage_entry.insert(0, str(row["daily_usage"]))

    def _on_save(self):
        name = self.name_entry.get().strip()
        qty = self.qty_entry.get().strip()
        date = self.date_entry.get().strip()
        usage = self.usage_entry.get().strip() or "0"

        if not name:
            show_error("Validation Error", "Item Name is required.")
            return
        if not qty or not validate_number(qty, allow_blank=False):
            show_error("Validation Error", "Quantity Added is required and must be a number.")
            return
        if not validate_date(date, allow_blank=False):
            show_error("Validation Error", "Date Added is required in YYYY-MM-DD format.")
            return
        if not validate_number(usage):
            show_error("Validation Error", "Daily Usage must be a number.")
            return

        if self.selected_id:
            db_manager.execute_query(
                "UPDATE feed_inventory SET item_name=?, quantity_added=?, date_added=?, "
                "daily_usage=? WHERE item_id=?",
                (name, float(qty), date, float(usage), self.selected_id),
            )
            db_manager.recalc_feed_stock(self.selected_id)
            show_info("Updated", "Feed item updated successfully.")
        else:
            item_id = db_manager.execute_query(
                "INSERT INTO feed_inventory (item_name, quantity_added, date_added, "
                "daily_usage, current_stock) VALUES (?, ?, ?, ?, ?)",
                (name, float(qty), date, float(usage), float(qty)),
            )
            db_manager.recalc_feed_stock(item_id)
            show_info("Saved", "Feed item added successfully.")
            
        self.parent_frame.refresh()
        self.destroy()

class FeedFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "🌾", "Feed & Inventory",
                              "Track feed stock levels with automatic depletion based on daily usage")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, padx=24, pady=(0, 10), sticky="ew")
        
        btn_new = make_button(action_bar, "➕ New Record", self._on_new_record)
        btn_new.pack(side="left", padx=(0, 10))
        btn_edit = make_button(action_bar, "✏️ Edit Record", self._on_edit_record, kind="secondary")
        btn_edit.pack(side="left", padx=(0, 10))
        btn_del = make_button(action_bar, "🗑️ Delete", self.delete_record, kind="danger")
        btn_del.pack(side="left", padx=(0, 10))
        btn_recalc = make_button(action_bar, "🔄 Recalculate All", self.recalc_all, kind="secondary")
        btn_recalc.pack(side="left")

        self._build_table()
        self.refresh()

    def _build_table(self):
        columns = [
            ("id", "ID", 50),
            ("name", "Item", 150),
            ("qty", "Qty Added (KG)", 130),
            ("date", "Date Added", 120),
            ("usage", "Daily Usage (KG)", 130),
            ("stock", "Current Stock (KG)", 140),
        ]
        self.card, self.tree = make_treeview(self, columns, height=18)
        self.card.grid(row=2, column=0, padx=24, pady=(0, 24), sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def refresh(self):
        self._load_table()

    def _load_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        low_color = theme.status_hex("Failed")

        rows = db_manager.fetch_all("SELECT * FROM feed_inventory WHERE is_deleted=0 ORDER BY item_name")
        for i, r in enumerate(rows):
            stock = r["current_stock"]
            is_low = stock <= (r["daily_usage"] or 0) * 3
            tags = ["evenrow" if i % 2 == 0 else "oddrow"]
            if is_low:
                self.tree.tag_configure("low_stock", foreground=low_color)
                tags.append("low_stock")
            self.tree.insert("", "end", values=(
                r["item_id"], r["item_name"], f"{r['quantity_added']:.1f}",
                r["date_added"] or "", f"{r['daily_usage']:.1f}", f"{stock:.1f}",
            ), tags=tuple(tags))

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], "values")
            self.selected_id = values[0]

    def _on_new_record(self):
        FeedFormModal(self.winfo_toplevel(), self)
        
    def _on_edit_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select an item from the table first.")
            return
        FeedFormModal(self.winfo_toplevel(), self, self.selected_id)

    def delete_record(self):
        if not self.selected_id:
            show_error("No Selection", "Select an item from the table first.")
            return
        if not ask_yes_no("Confirm Delete", "Delete this feed item? It will be moved to the Recycle Bin."):
            return
        db_manager.execute_query("UPDATE feed_inventory SET is_deleted=1 WHERE item_id=?", (self.selected_id,))
        show_info("Deleted", "Feed item moved to Recycle Bin.")
        self.selected_id = None
        self.refresh()

    def recalc_all(self):
        rows = db_manager.fetch_all("SELECT item_id FROM feed_inventory WHERE is_deleted=0")
        for r in rows:
            db_manager.recalc_feed_stock(r["item_id"])
        show_info("Recalculated", "Current stock recalculated for all items.")
        self.refresh()
