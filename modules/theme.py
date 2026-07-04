"""
modules/theme.py
------------------
Centralized design tokens for the Goat Farm Management System.

Design direction: "Modern Agri-Tech Dashboard" — a deep pasture-green /
warm wheat-gold identity (instead of CustomTkinter's default blue/green),
with a signature always-dark sidebar (regardless of light/dark content
mode) the way many modern SaaS dashboards (Linear, Notion, Vercel) keep a
persistent dark rail. This is the one bold move; everything else stays
disciplined: a warm neutral content background, one accent color used
sparingly for active/positive states, and a single danger color for
destructive actions.

Every module should import COLORS / FONTS from here instead of hardcoding
hex values, so the whole app stays visually consistent.
"""

import customtkinter as ctk

# ---------------------------------------------------------------------------
# Color tokens
# Most values are (light_mode, dark_mode) tuples, as CustomTkinter expects.
# ---------------------------------------------------------------------------
COLORS = {
    # Brand
    "primary":         ("#2563EB", "#3B82F6"),   # Modern Blue
    "primary_hover":   ("#1D4ED8", "#2563EB"),
    "accent":          ("#F59E0B", "#FCD34D"),   # Amber/Gold
    "accent_hover":    ("#D97706", "#F59E0B"),

    # Status / semantic
    "success":         ("#10B981", "#34D399"),
    "success_hover":   ("#059669", "#10B981"),
    "danger":          ("#EF4444", "#F87171"),
    "danger_hover":    ("#DC2626", "#EF4444"),
    "warning":         ("#F59E0B", "#FCD34D"),
    "info":            ("#3B82F6", "#60A5FA"),

    # Surfaces
    "bg":              ("#F8FAFC", "#0F172A"),   # Slate 50 / Slate 900
    "surface":         ("#FFFFFF", "#1E293B"),   # White / Slate 800
    "surface_alt":     ("#F1F5F9", "#334155"),   # Slate 100 / Slate 700
    "border":          ("#E2E8F0", "#475569"),

    # Sidebar (constant dark regardless of appearance mode — signature element)
    "sidebar_bg":      "#020617", # Slate 950
    "sidebar_bg_alt":  "#0F172A",
    "sidebar_active":  "#3B82F6",
    "sidebar_hover":   "#1E293B",
    "sidebar_text":    "#F8FAFC",
    "sidebar_text_muted": "#94A3B8",

    # Text
    "text":            ("#0F172A", "#F8FAFC"),
    "text_muted":      ("#64748B", "#94A3B8"),
    "text_on_accent":  "#020617",
}


def c(key):
    """Shortcut accessor: theme.c('primary') -> the (light, dark) tuple (or
    single value for sidebar constants)."""
    return COLORS[key]


# ---------------------------------------------------------------------------
# Typography
# Segoe UI is the native Windows 10/11 UI font, which keeps the app feeling
# like a native modern Windows application rather than a generic Tk app.
# ---------------------------------------------------------------------------
FONT_FAMILY = "Segoe UI"


def font(size=13, weight="normal"):
    """weight: 'normal' | 'bold'"""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


FONTS = {
    "logo":     lambda: font(18, "bold"),
    "h1":       lambda: font(26, "bold"),
    "h2":       lambda: font(18, "bold"),
    "subtitle": lambda: font(13, "normal"),
    "nav":      lambda: font(14, "bold"),
    "kpi_value": lambda: font(30, "bold"),
    "kpi_label": lambda: font(13, "normal"),
    "body":     lambda: font(13, "normal"),
    "body_bold": lambda: font(13, "bold"),
    "caption":  lambda: font(11, "normal"),
    "button":   lambda: font(13, "bold"),
}


def get_font(name):
    return FONTS[name]()


# ---------------------------------------------------------------------------
# Spacing scale (px) — keeps padding/margins consistent across modules
# ---------------------------------------------------------------------------
SPACE = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 20,
    "xl": 28,
}


# ---------------------------------------------------------------------------
# Status -> color key mapping, used by table row tagging (ui_helpers) so the
# same status always reads the same color everywhere in the app.
# ---------------------------------------------------------------------------
STATUS_COLOR_KEY = {
    # Goat Profile
    "Active": "success",
    "Sold": "warning",
    "Dead": "danger",
    # Breeding
    "Pregnant": "info",
    "Delivered": "success",
    "Failed": "danger",
    # Finance
    "Income": "success",
    "Expense": "danger",
    # Health
    "Vaccine": "info",
    "Deworming": "warning",
    "Illness": "danger",
}


def status_hex(status, mode=None):
    """Return a single hex color string for a status label, resolved for the
    current (or given) appearance mode. Used for Treeview row tag colors,
    which need a plain string rather than a (light, dark) tuple."""
    key = STATUS_COLOR_KEY.get(status, "text_muted")
    value = COLORS[key]
    if isinstance(value, str):
        return value
    mode = mode or ctk.get_appearance_mode()
    return value[1] if mode == "Dark" else value[0]
