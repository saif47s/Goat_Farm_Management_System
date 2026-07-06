import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import (
    make_treeview, insert_row, show_info, show_error, ask_yes_no, page_header, make_button
)

MODULE_QUERIES = {
    "Goat Profile": {
        "query": "SELECT tag_number, gender, status FROM goat_profile WHERE is_deleted=1",
        "id_col": "tag_number",
        "desc_col": "tag_number",
        "table": "goat_profile",
        "pk": "tag_number"
    },
    "Health Records": {
        "query": "SELECT record_id, goat_id, medicine_name, record_type FROM health_record WHERE is_deleted=1",
        "id_col": "record_id",
        "desc_col": "record_type",
        "table": "health_record",
        "pk": "record_id"
    },
    "Breeding": {
        "query": "SELECT breeding_id, female_id, male_id FROM breeding_record WHERE is_deleted=1",
        "id_col": "breeding_id",
        "desc_col": "female_id",
        "table": "breeding_record",
        "pk": "breeding_id"
    },
    "Finance": {
        "query": "SELECT transaction_id, category, amount FROM finance_record WHERE is_deleted=1",
        "id_col": "transaction_id",
        "desc_col": "category",
        "table": "finance_record",
        "pk": "transaction_id"
    },
    "Feed & Inventory": {
        "query": "SELECT item_id, item_name, current_stock FROM feed_inventory WHERE is_deleted=1",
        "id_col": "item_id",
        "desc_col": "item_name",
        "table": "feed_inventory",
        "pk": "item_id"
    }
}

class RecycleBinFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.selected_item = None # (table, pk_col, id)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "🗑️", "Recycle Bin",
                              "Restore or permanently delete removed records")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, padx=24, pady=(0, 10), sticky="ew")
        
        self.module_menu = ctk.CTkOptionMenu(action_bar, values=["All"] + list(MODULE_QUERIES.keys()), 
                                             command=self._on_module_change,
                                             fg_color=theme.c("primary"), button_color=theme.c("primary_hover"))
        self.module_menu.pack(side="left", padx=(0, 10))
        
        btn_restore = make_button(action_bar, "↩️ Restore", self._on_restore, kind="primary")
        btn_restore.pack(side="left", padx=(0, 10))
        btn_del = make_button(action_bar, "🔥 Delete Permanently", self._on_delete_permanently, kind="danger")
        btn_del.pack(side="left")

        self._build_table()
        self.refresh()

    def _build_table(self):
        columns = [
            ("module", "Module", 150),
            ("id", "Record ID", 100),
            ("desc", "Description", 300),
        ]
        self.card, self.tree = make_treeview(self, columns, height=18)
        self.card.grid(row=2, column=0, padx=24, pady=(0, 24), sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def refresh(self):
        self._load_table()

    def _on_module_change(self, value):
        self.refresh()

    def _load_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        selected_module = self.module_menu.get()
        
        records = []
        for mod, conf in MODULE_QUERIES.items():
            if selected_module != "All" and selected_module != mod:
                continue
                
            rows = db_manager.fetch_all(conf["query"])
            for r in rows:
                desc = str(r[conf["desc_col"]])
                if mod == "Health Records":
                    desc = f"Goat: {r['goat_id']} | Type: {desc} | Med: {r['medicine_name'] or ''}"
                elif mod == "Breeding":
                    desc = f"Female: {desc} | Male: {r['male_id']}"
                elif mod == "Finance":
                    desc = f"{desc} - ${r['amount']}"
                    
                records.append({
                    "module": mod,
                    "id": r[conf["id_col"]],
                    "desc": desc,
                    "table": conf["table"],
                    "pk": conf["pk"]
                })

        for i, r in enumerate(records):
            # Store table and pk info in invisible columns or just parse from memory?
            # We will use the treeview values but map them to the selected item.
            # Treeview only stores text. We'll store a reference string in the tags or just find it.
            # Actually, `iid` can be used to store data, but let's just make the values identifiable.
            row_id = self.tree.insert("", "end", values=(
                r["module"], r["id"], r["desc"]
            ), tags=("evenrow" if i % 2 == 0 else "oddrow",))
            
            # Map the row ID to the actual database info
            if not hasattr(self, "_row_data"):
                self._row_data = {}
            self._row_data[row_id] = (r["table"], r["pk"], r["id"])

    def _on_row_select(self, event):
        selected = self.tree.selection()
        if selected:
            row_id = selected[0]
            if hasattr(self, "_row_data") and row_id in self._row_data:
                self.selected_item = self._row_data[row_id]
            else:
                self.selected_item = None

    def _on_restore(self):
        if not self.selected_item:
            show_error("No Selection", "Select an item to restore.")
            return
            
        table, pk, rec_id = self.selected_item
        if not ask_yes_no("Confirm Restore", "Restore this record?"):
            return
            
        db_manager.execute_query(f"UPDATE {table} SET is_deleted=0 WHERE {pk}=?", (rec_id,))
        show_info("Restored", "Record has been restored.")
        self.selected_item = None
        self.refresh()

    def _on_delete_permanently(self):
        if not self.selected_item:
            show_error("No Selection", "Select an item to delete permanently.")
            return
            
        table, pk, rec_id = self.selected_item
        if not ask_yes_no("Confirm Delete", "Permanently delete this record? This action cannot be undone."):
            return
            
        db_manager.execute_query(f"DELETE FROM {table} WHERE {pk}=?", (rec_id,))
        show_info("Deleted", "Record has been permanently deleted.")
        self.selected_item = None
        self.refresh()
