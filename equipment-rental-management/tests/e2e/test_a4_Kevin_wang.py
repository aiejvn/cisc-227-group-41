"""
    E2E tests (Playwright) for Kevin Wang's selected workflows.
"""

import re
from datetime import date

from playwright.sync_api import Locator, Page, expect

BASE_URL = "http://127.0.0.1:5000"


def row_with_cell(page: Page, column: int, value) -> Locator:
    """Table row whose cell in `column` (1-based) is exactly `value`."""
    cell = page.locator(f"td:nth-child({column})", has_text=re.compile(rf"^{value}$"))
    return page.get_by_role("row").filter(has=cell)


def add_equipment_ui(page: Page, name, category, total_units) -> str:
    """Add equipment through the form and return the new item's ID."""
    page.goto(f"{BASE_URL}/ui/equipment")
    rows = page.get_by_role("row").filter(has_text=name)
    before = rows.count()

    form = page.locator("form").filter(has=page.get_by_role("button", name="Add Equipment"))
    form.get_by_label("Name").fill(name)
    form.get_by_label("Category").fill(category)
    form.get_by_label("Total Units").fill(str(total_units))
    form.get_by_role("button", name="Add Equipment").click()

    expect(rows).to_have_count(before + 1)
    new_row = rows.last
    cells = new_row.get_by_role("cell")
    expect(cells.nth(1)).to_have_text(name)
    expect(cells.nth(2)).to_have_text(category)
    expect(cells.nth(3)).to_have_text(str(total_units))
    expect(cells.nth(4)).to_have_text(str(total_units))
    return cells.first.inner_text()


def add_renter_ui(page: Page, name, email) -> str:
    """Add a renter through the form and return the new renter's ID."""
    page.goto(f"{BASE_URL}/ui/renters")
    rows = page.get_by_role("row").filter(has_text=name)
    before = rows.count()

    page.get_by_label("Name").fill(name)
    page.get_by_label("Email").fill(email)
    page.get_by_role("button", name="Add Renter").click()

    expect(rows).to_have_count(before + 1)
    cells = rows.last.get_by_role("cell")
    expect(cells.nth(1)).to_have_text(name)
    expect(cells.nth(2)).to_have_text(email)
    return cells.first.inner_text()


def test_rent_equipment_and_return_it(page: Page):
    equipment_id = add_equipment_ui(page, "Drill", "Power Tools", 2)
    renter_id = add_renter_ui(page, "Alice", "alice@example.com")
    today = date.today().isoformat()

    page.goto(f"{BASE_URL}/ui/rentals")
    page.get_by_label("Equipment ID").fill(equipment_id)
    page.get_by_label("Renter ID").fill(renter_id)
    page.get_by_label("Deposit").fill("10")
    page.get_by_role("button", name="Check Out").click()

    rental_row = row_with_cell(page, 2, equipment_id)
    expect(rental_row).to_have_count(1)
    cells = rental_row.get_by_role("cell")
    expect(cells.nth(2)).to_have_text(renter_id)
    expect(cells.nth(3)).to_have_text(today)  # Rental Date
    expect(cells.nth(5)).to_have_text("-")    # not returned yet

    rental_row.get_by_role("button", name="Return").click()

    expect(cells.nth(5)).to_have_text(today)  # Return Date filled in
    expect(rental_row.get_by_role("button", name="Return")).to_have_count(0)


def test_add_equipment_and_delete_it(page: Page):
    equipment_id = add_equipment_ui(page, "Drill", "Power Tools", 1)
    item_row = row_with_cell(page, 1, equipment_id)
    expect(item_row).to_have_count(1)

    item_row.get_by_role("button", name="Delete").click()

    # Other "Drill" rows may remain from earlier runs; this ID must be gone.
    expect(item_row).to_have_count(0)
