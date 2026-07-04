# Local Goat Farm Management System

A fully offline desktop app for managing a goat farm: goat profiles & lineage,
health/vaccination records, breeding & pregnancy tracking, finance/expense
tracking, and feed inventory — with a dashboard summarizing KPIs and alerts.

## Folder Structure

```
Goat_Farm_System/
├── database/
│   └── db_manager.py      # SQLite schema + all data access functions
├── modules/
│   ├── theme.py           # design tokens: colors, fonts, spacing (edit here to re-brand)
│   ├── ui_helpers.py      # themed Treeview, page headers, buttons, validation, dialogs
│   ├── dashboard.py       # Home screen: KPIs + alerts
│   ├── profile_ui.py      # Goat Profile (inventory & lineage)
│   ├── health_ui.py       # Health & Medical Records
│   ├── breeding_ui.py     # Breeding & Pregnancy
│   ├── finance_ui.py      # Finance & Expense Tracking
│   └── feed_ui.py         # Feed & Inventory
├── main.py                # Entry point / sidebar navigation
├── requirements.txt
└── README.md
```

## Design System

The app uses a "Modern Agri-Tech Dashboard" identity defined entirely in
`modules/theme.py` — a deep pasture-green + wheat-gold palette, with a
signature **always-dark sidebar** (regardless of light/dark content mode),
gold "pill" highlighting for the active nav item, icon-badge KPI cards,
and consistent status-colored table rows (Active/Pregnant/Income = green
tones, Sold/Deworming = amber, Dead/Failed/Expense = red, Vaccine/Pregnant
alerts = blue). To re-theme the whole app (e.g. a different accent color),
edit the `COLORS` dict in `modules/theme.py` — every module reads from it,
nothing is hardcoded per-screen.

Note: the sidebar and KPI icons use emoji (🐐 💉 ❤️ 💰 🌾) which render
natively via Segoe UI Emoji on Windows 10/11 — no extra font install needed
on the target OS.

## Setup (Windows)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

On first run, `farm_data.db` (SQLite) is created automatically next to
`main.py` — no manual database setup needed.

## Features by Module

- **Dashboard**: Total active goats, this month's income vs expense, and
  alerts for upcoming/overdue vaccine & deworming due dates and upcoming
  kidding (expected deliveries), all within a 14-day window.
- **Goat Profile**: Add/update/delete goats. Mother/Father dropdowns are
  auto-populated from existing active female/male goats (lineage tracking).
  Also tracks **Source** (Born on Farm / Purchased), **Color**, **Horns**
  (Yes/No/Unknown), and shows a live, auto-calculated **Age** (from DOB —
  e.g. "3 mo" or "2 yrs 4 mo") both while typing in the form and in the
  table column.
- **Health Records**: Log vaccines, deworming, or illness events per goat,
  with cost and next-due-date (drives the dashboard alerts).
- **Breeding**: Log matings; expected delivery date is auto-calculated as
  `mating_date + 150 days` (standard goat gestation) and kept in sync
  whenever you edit the mating date.
- **Finance**: Log income/expense transactions with category and running
  monthly summary (Income / Expense / Net) shown in the side panel.
- **Feed & Inventory**: Track feed stock; current stock is auto-calculated
  as `quantity_added - (daily_usage × days_elapsed)`, with a low-stock
  highlight in the table and a "Recalculate All Stock" button.

Every module's table supports click-to-select → the form auto-fills →
Update or Delete acts on that record. "Clear Form" resets to add-new mode.
**Note:** after a successful Save or Update, the form clears itself (so
you're ready to enter the next record) — if you want to Delete right after
an Update, click the row again first.

### Scrolling & smaller screens

- Every form panel (Goat Profile, Health, Breeding, Finance, Feed) is
  independently scrollable, so nothing gets clipped on smaller/laptop
  screens — extra fields (like the longer Goat Profile form) just scroll
  instead of overflowing.
- Every table has both a vertical **and horizontal** scrollbar. Columns
  keep a fixed, readable width instead of being squeezed to fit, so wide
  tables (e.g. Goat Profile with 11 columns) scroll sideways rather than
  truncating data. You can also hold **Shift** and use the mouse wheel to
  scroll a table horizontally.
- The Dashboard's two alert panels (Health Due Dates / Upcoming Kidding)
  scroll independently if there are more alerts than fit on screen.

## Packaging to a standalone .exe (PyInstaller)

From inside the `Goat_Farm_System` folder (with your venv active):

```bat
pyinstaller --noconfirm --onefile --windowed ^
    --name "GoatFarmManager" ^
    --add-data "database;database" ^
    --add-data "modules;modules" ^
    --collect-data customtkinter ^
    main.py
```

- `--windowed` suppresses the console window (GUI-only app).
- `--collect-data customtkinter` bundles CustomTkinter's theme/asset JSON
  files, which PyInstaller sometimes misses otherwise (shows up as a theme
  loading error on first launch if omitted).
- The resulting `GoatFarmManager.exe` will be in `dist/`. `farm_data.db` is
  created next to the .exe on first run, so just ship that single file (or
  the whole `dist` folder) to any Windows machine — no Python install
  needed on the target machine.

## Notes / Possible Extensions

- Delete on **Goat Profile** cascades to that goat's Health and Breeding
  records (SQLite `ON DELETE CASCADE`), so double-check before deleting.
- Dates are entered as plain text in `YYYY-MM-DD` format and validated on
  save; you can swap the `CTkEntry` date fields for a calendar picker
  widget (e.g. `tkcalendar`) later if you want click-to-pick dates.
- The alert window (14 days) is a constant (`days_ahead`) in the relevant
  `db_manager.py` functions — easy to change or expose as a settings option.
