"""
modules/ui_helpers.py
----------------------
Small shared utilities used by every module UI: themed ttk.Treeview styling
(row striping + status-color tags), validation, and message dialogs.
"""

from datetime import datetime
from tkinter import ttk, messagebox
import customtkinter as ctk
from modules import theme


# ---------------------------------------------------------------------------
# ttk.Treeview styling (ttk doesn't auto-follow CustomTkinter's theme, so we
# style it once — using our brand tokens — to look intentional in both
# light and dark mode instead of the default OS-grey ttk look).
# ---------------------------------------------------------------------------
def _resolve(value):
    """Resolve a (light, dark) tuple from theme.COLORS to the current mode."""
    if isinstance(value, str):
        return value
    mode = ctk.get_appearance_mode()
    return value[1] if mode == "Dark" else value[0]


def setup_treeview_style():
    style = ttk.Style()
    style.theme_use("clam")

    field_bg = _resolve(theme.c("surface"))
    heading_bg = _resolve(theme.c("primary"))
    fg = _resolve(theme.c("text"))
    selected = _resolve(theme.c("accent"))
    text_on_accent = theme.COLORS["text_on_accent"]

    style.configure(
        "Custom.Treeview",
        background=field_bg,
        foreground=fg,
        fieldbackground=field_bg,
        rowheight=30,
        borderwidth=0,
        font=(theme.FONT_FAMILY, 11),
    )
    style.configure(
        "Custom.Treeview.Heading",
        background=heading_bg,
        foreground="#FFFFFF",
        font=(theme.FONT_FAMILY, 11, "bold"),
        relief="flat",
        padding=(8, 8),
    )
    style.map(
        "Custom.Treeview",
        background=[("selected", selected)],
        foreground=[("selected", text_on_accent)],
    )
    style.map("Custom.Treeview.Heading", background=[("active", heading_bg)])
    style.layout("Custom.Treeview", [
        ("Custom.Treeview.treearea", {"sticky": "nswe"})
    ])


def make_treeview(parent, columns, height=15):
    """Create a styled ttk.Treeview with BOTH vertical and horizontal
    scrollbars, wrapped in a rounded CTkFrame "card" so it visually matches
    the rest of the UI. `columns` is a list of (col_id, heading_text, width)
    tuples. Columns keep their given width (stretch=False) instead of being
    squeezed to fit — if the table is wider than the visible area, the user
    scrolls horizontally rather than losing data off the edge.
    Returns (container_frame, treeview)."""
    setup_treeview_style()

    card = ctk.CTkFrame(parent, corner_radius=12, fg_color=theme.c("surface"),
                         border_width=1, border_color=theme.c("border"))
    card.grid_rowconfigure(0, weight=1)
    card.grid_columnconfigure(0, weight=1)

    inner = ctk.CTkFrame(card, fg_color="transparent")
    inner.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    inner.grid_rowconfigure(0, weight=1)
    inner.grid_columnconfigure(0, weight=1)

    tree = ttk.Treeview(
        inner,
        columns=[col[0] for col in columns],
        show="headings",
        height=height,
        style="Custom.Treeview",
    )
    for col_id, heading, width in columns:
        tree.heading(col_id, text=heading)
        tree.column(col_id, width=width, minwidth=width, anchor="w", stretch=True)

    vsb = ttk.Scrollbar(inner, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(inner, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")

    def _on_shift_mousewheel(event):
        tree.xview_scroll(int(-1 * (event.delta / 120)), "units")
    tree.bind("<Shift-MouseWheel>", _on_shift_mousewheel)

    # Base row striping (applied first; status tags below take visual
    # priority for the foreground text color when both are present).
    stripe_even = _resolve(theme.c("surface"))
    stripe_odd = _resolve(theme.c("surface_alt"))
    tree.tag_configure("evenrow", background=stripe_even)
    tree.tag_configure("oddrow", background=stripe_odd)

    return card, tree


def insert_row(tree, values, index, status=None):
    """Insert a row with automatic even/odd striping plus, if `status` is
    given, a foreground color pulled from theme.status_hex so the same
    status word (Active, Pregnant, Expense, ...) always reads the same
    color across every module's table."""
    tags = ["evenrow" if index % 2 == 0 else "oddrow"]
    if status:
        tag_name = f"status_{status.replace(' ', '_')}"
        tree.tag_configure(tag_name, foreground=theme.status_hex(status))
        tags.append(tag_name)
    tree.insert("", "end", values=values, tags=tuple(tags))


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def validate_date(date_str, allow_blank=True):
    """Return True if date_str is empty (and allow_blank) or matches YYYY-MM-DD."""
    if not date_str:
        return allow_blank
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_number(value_str, allow_blank=True):
    if not value_str:
        return allow_blank
    try:
        float(value_str)
        return True
    except ValueError:
        return False


def today_str():
    return datetime.now().strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Messagebox wrappers (kept centralised in case we want to restyle later)
# ---------------------------------------------------------------------------
def show_error(title, message):
    messagebox.showerror(title, message)


def show_info(title, message):
    messagebox.showinfo(title, message)


def ask_yes_no(title, message):
    return messagebox.askyesno(title, message)


# ---------------------------------------------------------------------------
# Reusable page header (title + subtitle), used at the top of every module
# ---------------------------------------------------------------------------
def page_header(parent, icon, title, subtitle):
    header = ctk.CTkFrame(parent, fg_color="transparent")

    row = ctk.CTkFrame(header, fg_color="transparent")
    row.pack(anchor="w", fill="x")

    icon_badge = ctk.CTkLabel(
        row, text=icon, font=ctk.CTkFont(size=22),
        width=44, height=44, corner_radius=12,
        fg_color=theme.c("primary"), text_color="#FFFFFF",
    )
    icon_badge.pack(side="left", padx=(0, 12))

    text_col = ctk.CTkFrame(row, fg_color="transparent")
    text_col.pack(side="left", anchor="w")

    ctk.CTkLabel(text_col, text=title, font=theme.get_font("h1"),
                 text_color=theme.c("text")).pack(anchor="w")
    ctk.CTkLabel(text_col, text=subtitle, font=theme.get_font("subtitle"),
                 text_color=theme.c("text_muted")).pack(anchor="w")

    return header


# ---------------------------------------------------------------------------
# Reusable card-style form container
# ---------------------------------------------------------------------------
def form_card(parent, width=None):
    outer = ctk.CTkFrame(
        parent, corner_radius=14,
        fg_color=theme.c("surface"), border_width=1, border_color=theme.c("border"),
    )
    if width:
        outer.configure(width=width)
    return outer


# ---------------------------------------------------------------------------
# Themed button factory (keeps every Save/Update/Delete/Clear button
# consistent across all five modules)
# ---------------------------------------------------------------------------
def make_button(parent, text, command=None, kind="primary"):
    palette = {
        "primary": (theme.c("primary"), theme.c("primary_hover"), "#FFFFFF"),
        "accent":  (theme.c("accent"), theme.c("accent_hover"), theme.COLORS["text_on_accent"]),
        "danger":  (theme.c("danger"), theme.c("danger_hover"), "#FFFFFF"),
        "muted":   (theme.c("surface_alt"), theme.c("border"), theme.c("text")),
        "secondary": (theme.c("surface_alt"), theme.c("border"), theme.c("text")),
    }
    fg, hover, text_color = palette.get(kind, palette["primary"])
    return ctk.CTkButton(
        parent, text=text, command=command,
        fg_color=fg, hover_color=hover, text_color=text_color,
        font=theme.get_font("button"), corner_radius=8, height=36,
    )

# ---------------------------------------------------------------------------
# Themed Date Picker
# ---------------------------------------------------------------------------
def themed_date_entry(parent):
    try:
        from tkcalendar import DateEntry
    except ImportError:
        # Fallback if tkcalendar is not installed
        entry = ctk.CTkEntry(parent, placeholder_text=today_str(), height=34)
        entry.insert(0, today_str())
        return entry

    bg = _resolve(theme.c("surface"))
    fg = _resolve(theme.c("text"))
    primary = _resolve(theme.c("primary"))
    accent = _resolve(theme.c("accent"))
    
    # We create a wrapper frame so it takes up similar space to a CTkEntry
    frame = ctk.CTkFrame(parent, height=34, fg_color="transparent")
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(0, weight=1)
    
    # tkcalendar DateEntry
    entry = DateEntry(
        frame,
        width=12,
        background=primary,
        foreground='white',
        borderwidth=0,
        date_pattern='y-mm-dd',
        headersbackground=primary,
        headersforeground='white',
        selectbackground=accent,
        selectforeground='black',
        normalbackground=bg,
        normalforeground=fg,
        bottombackground=bg,
        disabledbackground=bg,
        weekendbackground=bg,
        weekendforeground=fg,
        othermonthbackground=bg,
        othermonthwebackground=bg,
        font=(theme.FONT_FAMILY, 11)
    )
    # Give it some internal padding to look taller
    entry.grid(row=0, column=0, sticky="ew", ipady=6)
    
    # Expose standard CTkEntry methods on the frame so the rest of the app doesn't break
    frame.get = entry.get
    
    def _delete(first, last=None):
        entry.delete(first, last)
    frame.delete = _delete
    
    def _insert(index, string):
        entry.insert(index, string)
    frame.insert = _insert
    
    return frame
