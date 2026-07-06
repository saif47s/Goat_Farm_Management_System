"""
main.py
-------
Entry point for the Local Goat Farm Management System.

Sets up:
    * The database (creates farm_data.db + tables on first run).
    * A CustomTkinter window with a branded left sidebar for navigation
      (constant dark pasture-green rail with a wheat-gold active indicator —
      the app's signature visual identity, independent of light/dark mode).
    * Frame-swapping logic so only one module is visible at a time.

Run with:  python main.py
Freeze with:  pyinstaller --noconfirm --onefile --windowed main.py
              (see the packaging notes at the bottom of this file)
"""

import sys
import os
import customtkinter as ctk

# Make sure "database" and "modules" packages are importable regardless of
# the working directory the app is launched from (important for PyInstaller).
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import db_manager
from modules import theme
from modules.dashboard import DashboardFrame
from modules.profile_ui import ProfileFrame
from modules.health_ui import HealthFrame
from modules.breeding_ui import BreedingFrame
from modules.finance_ui import FinanceFrame
from modules.feed_ui import FeedFrame
from modules.recycle_bin_ui import RecycleBinFrame
from modules.backup_ui import BackupRestoreFrame


# ---------------------------------------------------------------------------
# Appearance
# ---------------------------------------------------------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")   # base theme; we override colors via modules/theme.py


NAV_ITEMS = [
    ("🏠", "Dashboard"),
    ("📋", "Goat Profile"),
    ("💉", "Health Records"),
    ("❤️", "Breeding"),
    ("💰", "Finance"),
    ("🌾", "Feed & Inventory"),
    ("🗑️", "Recycle Bin"),
    ("🔄", "Backup & Sync"),
]


class GoatFarmApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Goat Farm Manager")
        self.geometry("1280x760")
        self.minsize(1080, 640)
        self.configure(fg_color=theme.c("bg"))

        db_manager.initialize_database()

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_area()

        self.frames = {}
        self.frame_classes = {
            "Dashboard": DashboardFrame,
            "Goat Profile": ProfileFrame,
            "Health Records": HealthFrame,
            "Breeding": BreedingFrame,
            "Finance": FinanceFrame,
            "Feed & Inventory": FeedFrame,
            "Recycle Bin": RecycleBinFrame,
            "Backup & Sync": BackupRestoreFrame,
        }

        self.show_frame("Dashboard")

    # ------------------------------------------------------------------
    # Sidebar — the signature element: always-dark pasture-green rail
    # ------------------------------------------------------------------
    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0,
                                     fg_color=theme.COLORS["sidebar_bg"])
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(len(NAV_ITEMS) + 3, weight=1)

        # --- Brand / logo block ---
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, padx=20, pady=(26, 24), sticky="w")

        badge = ctk.CTkLabel(
            brand, text="🐐", font=ctk.CTkFont(size=22),
            width=44, height=44, corner_radius=12,
            fg_color=theme.COLORS["sidebar_active"],
            text_color=theme.COLORS["text_on_accent"],
        )
        badge.grid(row=0, column=0, rowspan=2, padx=(0, 10))

        ctk.CTkLabel(brand, text="Goat Farm", font=theme.get_font("logo"),
                     text_color=theme.COLORS["sidebar_text"]).grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(brand, text="MANAGEMENT SYSTEM", font=theme.font(10, "bold"),
                     text_color=theme.COLORS["sidebar_text_muted"]).grid(row=1, column=1, sticky="w")

        # --- Divider ---
        divider = ctk.CTkFrame(self.sidebar, height=1, fg_color=theme.COLORS["sidebar_hover"])
        divider.grid(row=1, column=0, padx=20, pady=(0, 14), sticky="ew")

        # --- Nav items ---
        self.nav_buttons = {}
        for i, (icon, key) in enumerate(NAV_ITEMS, start=2):
            item = self._build_nav_item(icon, key)
            item.grid(row=i, column=0, padx=14, pady=3, sticky="ew")
            self.nav_buttons[key] = item

        # --- Bottom: appearance switcher & watermark ---
        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.grid(row=len(NAV_ITEMS) + 4, column=0, padx=20, pady=(0, 22), sticky="ew")

        ctk.CTkLabel(bottom, text="Developed BY", font=theme.font(9),
                     text_color=theme.COLORS["sidebar_text_muted"]).pack(anchor="w")
        ctk.CTkLabel(bottom, text="SAIF Professional Enterprise", font=theme.font(10, "bold"),
                     text_color=theme.COLORS["sidebar_text"]).pack(anchor="w", pady=(0, 15))

        ctk.CTkLabel(bottom, text="APPEARANCE", font=theme.font(10, "bold"),
                     text_color=theme.COLORS["sidebar_text_muted"]).pack(anchor="w", pady=(0, 6))
        self.appearance_menu = ctk.CTkSegmentedButton(
            bottom, values=["Dark", "Light"], command=self._change_appearance_mode,
            fg_color=theme.COLORS["sidebar_hover"],
            selected_color=theme.COLORS["sidebar_active"],
            selected_hover_color=theme.COLORS["sidebar_active"],
            unselected_color=theme.COLORS["sidebar_hover"],
            unselected_hover_color=theme.COLORS["sidebar_hover"],
            text_color=theme.COLORS["sidebar_text"],
            text_color_disabled=theme.COLORS["sidebar_text_muted"],
        )
        self.appearance_menu.set("Dark")
        self.appearance_menu.pack(fill="x")

    def _build_nav_item(self, icon, key):
        """A nav 'pill': transparent by default, gold-filled when active."""
        btn = ctk.CTkButton(
            self.sidebar,
            text=f"  {icon}   {key}",
            anchor="w",
            height=42,
            corner_radius=10,
            font=theme.get_font("nav"),
            fg_color="transparent",
            hover_color=theme.COLORS["sidebar_hover"],
            text_color=theme.COLORS["sidebar_text"],
            command=lambda k=key: self.show_frame(k),
        )
        return btn

    def _change_appearance_mode(self, mode: str):
        ctk.set_appearance_mode(mode)
        # Treeview (ttk) styling and status colors are resolved per-mode, so
        # force a refresh of the currently visible frame to repaint them.
        current = getattr(self, "_current_frame_key", None)
        if current and current in self.frames:
            frame = self.frames[current]
            if hasattr(frame, "refresh"):
                frame.refresh()

    # ------------------------------------------------------------------
    # Content area
    # ------------------------------------------------------------------
    def _build_content_area(self):
        self.content_container = ctk.CTkFrame(self, corner_radius=0, fg_color=theme.c("bg"))
        self.content_container.grid(row=0, column=1, sticky="nsew")
        self.content_container.grid_rowconfigure(0, weight=1)
        self.content_container.grid_columnconfigure(0, weight=1)

    # ------------------------------------------------------------------
    # Navigation logic
    # ------------------------------------------------------------------
    def show_frame(self, key):
        self._current_frame_key = key

        for btn_key, btn in self.nav_buttons.items():
            if btn_key == key:
                btn.configure(fg_color=theme.COLORS["sidebar_active"],
                              text_color=theme.COLORS["text_on_accent"],
                              hover_color=theme.COLORS["sidebar_active"])
            else:
                btn.configure(fg_color="transparent",
                              text_color=theme.COLORS["sidebar_text"],
                              hover_color=theme.COLORS["sidebar_hover"])

        for frame in self.frames.values():
            frame.grid_forget()

        if key not in self.frames:
            frame_class = self.frame_classes[key]
            frame = frame_class(self.content_container)
            self.frames[key] = frame

        frame = self.frames[key]
        frame.grid(row=0, column=0, sticky="nsew")

        if hasattr(frame, "refresh"):
            frame.refresh()


if __name__ == "__main__":
    app = GoatFarmApp()
    app.mainloop()


# ---------------------------------------------------------------------------
# Packaging notes (PyInstaller)
# ---------------------------------------------------------------------------
# 1. pip install customtkinter pyinstaller
# 2. From the Goat_Farm_System folder, run:
#       pyinstaller --noconfirm --onefile --windowed ^
#           --name "GoatFarmManager" ^
#           --add-data "database;database" ^
#           --add-data "modules;modules" ^
#           --collect-data customtkinter ^
#           main.py
#    (On Windows use ";" as the --add-data separator; on macOS/Linux use ":")
# 3. farm_data.db is created next to the .exe on first run (BASE_DIR in
#    db_manager.py resolves relative to the script/executable location).
