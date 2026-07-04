"""
modules/dashboard.py
---------------------
Home screen: KPI summary cards + alerts for upcoming vaccines/deworming and
upcoming kidding (expected deliveries).
"""

from datetime import datetime
import customtkinter as ctk
from database import db_manager
from modules import theme
from modules.ui_helpers import page_header


class DashboardFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.grid_columnconfigure((0, 1, 2), weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, "🏠", "Dashboard",
                              "A quick look at your herd, this month's finances, and what needs attention")
        header.grid(row=0, column=0, columnspan=3, padx=24, pady=(24, 16), sticky="w")

        self._build_kpi_cards()
        self._build_alerts_section()

    # ------------------------------------------------------------------
    # KPI cards
    # ------------------------------------------------------------------
    def _build_kpi_cards(self):
        self.card_goats = self._make_card("🐐", "Total Active Goats", "primary")
        self.card_income = self._make_card("📈", "Income This Month", "success")
        self.card_expense = self._make_card("📉", "Expense This Month", "danger")

        self.card_goats.grid(row=1, column=0, padx=(24, 8), pady=8, sticky="nsew")
        self.card_income.grid(row=1, column=1, padx=8, pady=8, sticky="nsew")
        self.card_expense.grid(row=1, column=2, padx=(8, 24), pady=8, sticky="nsew")

    def _make_card(self, icon, label_text, color_key):
        card = ctk.CTkFrame(self, corner_radius=16, fg_color=theme.c("surface"),
                             border_width=1, border_color=theme.c("border"))
        card.grid_columnconfigure(0, weight=1)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 8))
        top_row.grid_columnconfigure(1, weight=1)

        icon_badge = ctk.CTkLabel(
            top_row, text=icon, font=ctk.CTkFont(size=24),
            width=52, height=52, corner_radius=14,
            fg_color=theme.c(color_key), text_color="#FFFFFF",
        )
        icon_badge.grid(row=0, column=0, sticky="w")

        label = ctk.CTkLabel(card, text=label_text, font=theme.get_font("h2"),
                              text_color=theme.c("text_muted"), anchor="w")
        label.grid(row=1, column=0, sticky="w", padx=24, pady=(8, 4))

        value = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(family=theme.FONT_FAMILY, size=42, weight="bold"),
                              text_color=theme.c("text"), anchor="w")
        value.grid(row=2, column=0, sticky="w", padx=24, pady=(0, 24))

        card.value_label = value
        return card

    # ------------------------------------------------------------------
    # Alerts section
    # ------------------------------------------------------------------
    def _build_alerts_section(self):
        alerts_container = ctk.CTkFrame(self, fg_color="transparent")
        alerts_container.grid(row=2, column=0, columnspan=3, padx=24, pady=(12, 24), sticky="nsew")
        alerts_container.grid_columnconfigure((0, 1), weight=1)
        alerts_container.grid_rowconfigure(0, weight=1)

        self.health_scroll = self._build_alert_panel(
            alerts_container, "💉", "Upcoming Health Due Dates",
            "Vaccines & deworming due in the next 14 days", column=0,
        )
        self.breeding_scroll = self._build_alert_panel(
            alerts_container, "🍼", "Upcoming Kidding",
            "Expected deliveries in the next 14 days", column=1,
        )

    def _build_alert_panel(self, parent, icon, title, subtitle, column):
        panel = ctk.CTkFrame(parent, corner_radius=16, fg_color=theme.c("surface"),
                              border_width=1, border_color=theme.c("border"))
        panel.grid(row=0, column=column, padx=8 if column == 0 else (8, 0), pady=0, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        head = ctk.CTkFrame(panel, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 12))
        ctk.CTkLabel(head, text=f"{icon}  {title}", font=ctk.CTkFont(family=theme.FONT_FAMILY, size=20, weight="bold"),
                     text_color=theme.c("text")).pack(anchor="w")
        ctk.CTkLabel(head, text=subtitle, font=theme.get_font("body"),
                     text_color=theme.c("text_muted")).pack(anchor="w", pady=(4, 0))

        scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 16))
        scroll.grid_columnconfigure(0, weight=1)
        return scroll

    def _alert_row(self, parent, index, badge_text, badge_color, title, subtitle):
        row = ctk.CTkFrame(parent, corner_radius=10, fg_color=theme.c("surface_alt"))
        row.grid(row=index, column=0, sticky="ew", pady=4, padx=2)
        row.grid_columnconfigure(1, weight=1)

        bar = ctk.CTkFrame(row, width=4, corner_radius=2, fg_color=theme.c(badge_color))
        bar.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(8, 10), pady=8)

        badge = ctk.CTkLabel(
            row, text=badge_text, font=theme.font(11, "bold"),
            text_color="#FFFFFF", fg_color=theme.c(badge_color),
            corner_radius=8, width=76, height=24,
        )
        badge.grid(row=0, column=1, sticky="w", pady=(12, 0))

        ctk.CTkLabel(row, text=title, font=theme.get_font("body_bold"),
                     text_color=theme.c("text"), anchor="w").grid(
            row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 8))

    def _empty_state(self, parent, icon, message):
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.grid(row=0, column=0, sticky="nsew", pady=40)
        ctk.CTkLabel(wrap, text=icon, font=ctk.CTkFont(size=36)).pack()
        ctk.CTkLabel(wrap, text=message, font=theme.get_font("body"),
                     text_color=theme.c("text_muted")).pack(pady=(12, 0))

    # ------------------------------------------------------------------
    # Data refresh
    # ------------------------------------------------------------------
    def refresh(self):
        total_goats = db_manager.get_total_active_goats()
        income, expense = db_manager.get_month_income_expense()

        self.card_goats.value_label.configure(text=str(total_goats))
        self.card_income.value_label.configure(text=f"{income:,.0f}")
        self.card_expense.value_label.configure(text=f"{expense:,.0f}")

        self._refresh_health_alerts()
        self._refresh_breeding_alerts()

    def _clear_scroll(self, scroll_frame):
        for widget in scroll_frame.winfo_children():
            widget.destroy()

    def _refresh_health_alerts(self):
        self._clear_scroll(self.health_scroll)
        alerts = db_manager.get_upcoming_health_alerts(days_ahead=14)

        if not alerts:
            self._empty_state(self.health_scroll, "✅", "All caught up — nothing due in the next 14 days.")
            return

        today = datetime.now().strftime("%Y-%m-%d")
        for i, rec in enumerate(alerts):
            overdue = rec["next_due_date"] < today
            badge_text, badge_color = ("OVERDUE", "danger") if overdue else ("UPCOMING", "warning")
            title = (f"Goat {rec['goat_id']} — {rec['record_type']}"
                      f" ({rec['medicine_name'] or 'N/A'}) · due {rec['next_due_date']}")
            self._alert_row(self.health_scroll, i, badge_text, badge_color, title, "")

    def _refresh_breeding_alerts(self):
        self._clear_scroll(self.breeding_scroll)
        alerts = db_manager.get_upcoming_deliveries(days_ahead=14)

        if not alerts:
            self._empty_state(self.breeding_scroll, "🐐", "No kidding expected in the next 14 days.")
            return

        today = datetime.now().strftime("%Y-%m-%d")
        for i, rec in enumerate(alerts):
            overdue = rec["expected_delivery"] < today
            badge_text, badge_color = ("OVERDUE", "danger") if overdue else ("UPCOMING", "info")
            title = (f"Doe {rec['female_id']} × {rec['male_id'] or 'N/A'}"
                      f" · expected {rec['expected_delivery']}")
            self._alert_row(self.breeding_scroll, i, badge_text, badge_color, title, "")
