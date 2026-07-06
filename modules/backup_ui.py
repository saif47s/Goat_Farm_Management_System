import customtkinter as ctk
from tkinter import filedialog
import os
import shutil
from database import db_manager
from .ui_helpers import page_header, make_button, show_error, show_info

class BackupRestoreFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "🔄", "Backup & Sync", "Backup, Restore, or Merge Database Records")
        header.grid(row=0, column=0, padx=24, pady=(24, 14), sticky="w")

        # Container for actions
        self.card = ctk.CTkFrame(self, corner_radius=15, fg_color=("gray90", "gray13"))
        self.card.grid(row=1, column=0, padx=24, pady=10, sticky="nsew")
        self.card.grid_columnconfigure((0, 1), weight=1)

        # Backup Section
        self._build_section(
            self.card, 0, 
            "📤 Backup Database", 
            "Save a copy of your entire farm database to a safe location.",
            "Backup Now", self._on_backup, "primary"
        )

        # Restore Section
        self._build_section(
            self.card, 1, 
            "📥 Restore Database", 
            "Restore the database from a previous backup file. (Warning: Overwrites current data)",
            "Restore Backup", self._on_restore, "danger"
        )

        # Merge Section
        self._build_section(
            self.card, 2, 
            "🔗 Merge Database", 
            "Merge records from another computer into this system. Duplicate records will be ignored.",
            "Merge Data", self._on_merge, "secondary"
        )

    def _build_section(self, parent, row, title, desc, btn_text, btn_command, btn_kind):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=0, columnspan=2, padx=20, pady=15, sticky="ew")
        
        lbl_title = ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=18, weight="bold"))
        lbl_title.pack(anchor="w")
        
        lbl_desc = ctk.CTkLabel(frame, text=desc, font=ctk.CTkFont(size=14), text_color="gray")
        lbl_desc.pack(anchor="w", pady=(5, 10))
        
        btn = make_button(frame, btn_text, btn_command, kind=btn_kind)
        btn.pack(anchor="w")

    def _on_backup(self):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
            initialfile="farm_data_backup.db",
            title="Save Backup"
        )
        if not filepath:
            return
            
        try:
            shutil.copy2(db_manager.DB_NAME, filepath)
            show_info("Success", f"Database successfully backed up to:\n{filepath}")
        except Exception as e:
            show_error("Backup Failed", f"An error occurred during backup:\n{str(e)}")

    def _on_restore(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
            title="Select Backup File to Restore"
        )
        if not filepath:
            return
            
        import tkinter.messagebox as mb
        if not mb.askyesno("Confirm Restore", "Are you sure you want to restore this database? This will REPLACE all current data. You will need to restart the application after restoring."):
            return
            
        try:
            # We can't safely overwrite while the connection might be open, but SQLite usually allows it if no active transaction.
            shutil.copy2(filepath, db_manager.DB_NAME)
            show_info("Restore Complete", "Database restored successfully!\nPlease restart the application to see the changes.")
        except Exception as e:
            show_error("Restore Failed", f"An error occurred during restore:\n{str(e)}")

    def _on_merge(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
            title="Select Database to Merge"
        )
        if not filepath:
            return
            
        try:
            db_manager.merge_databases(filepath)
            show_info("Merge Complete", "Database records have been merged successfully!")
        except Exception as e:
            show_error("Merge Failed", f"An error occurred during merge:\n{str(e)}")
