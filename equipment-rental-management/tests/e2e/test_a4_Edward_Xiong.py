"""
    End to End tests (Playwright) for Edward Xiong's selected workflows.
"""

import re
from playwright.sync_api import Locator, Page, expect
BASE_URL = "http://127.0.0.1:5000"


def row_with_cell(page: Page, column: int, value) -> Locator:
    """Find a table row whose specified cell exactly matches a value."""

    cell = page.locator(f"td:nth-child({column})",
                        has_text=re.compile(rf"^{re.escape(str(value))}$")
    )
    return page.get_by_role("row").filter(has=cell)


def add_equipment_ui(page: Page, name: str, category: str, total_units: int) -> str:
    """Create equipment through the browser and return its ID."""

    page.goto(f"{BASE_URL}/ui/equipment")
    rows = page.get_by_role("row").filter(has_text=name)
    before = rows.count()

    form = page.locator("form").filter(
        has=page.get_by_role("button", name = "Add Equipment")
    )

    form.get_by_label("Name").fill(name)
    form.get_by_label("Category").fill(category)
    form.get_by_label("Total Units").fill(str(total_units))

    form.get_by_role("button", name = "Add Equipment").click()
    expect(rows).to_have_count(before + 1)
    cells = rows.last.get_by_role("cell")

    expect(cells.nth(1)).to_have_text(name)
    expect(cells.nth(2)).to_have_text(category)
    expect(cells.nth(3)).to_have_text(str(total_units))
    expect(cells.nth(4)).to_have_text(str(total_units))
    return cells.first.inner_text()


def add_renter_ui(page: Page, name: str, email: str) -> str:
    """Create a renter through the browser and return their ID."""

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


def checkout_ui(page: Page, equipment_id: str, renter_id: str):
    """Attempt to check out equipment through the Rentals page."""

    page.goto(f"{BASE_URL}/ui/rentals")
    page.get_by_label("Equipment ID").fill(equipment_id)
    page.get_by_label("Renter ID").fill(renter_id)
    page.get_by_role("button", name="Check Out").click()


def set_service_status(page, equipment_id, equipment_name, in_service):
    page.goto(f"{BASE_URL}/ui/equipment")

    row = row_with_cell(page, 1, equipment_id)

    checkbox = row.get_by_role("checkbox", 
                               name=f"Equipment in service: {equipment_name}")

    # Perform status change only when necessary
    if in_service:
        if not checkbox.is_checked():
            with page.expect_response(
                lambda response:
                    response.request.method == "POST"
                    and response.url.endswith(
                        f"/ui/equipment/{equipment_id}/status"
                    )
            ):
                checkbox.check()
    else:
        if checkbox.is_checked():
            with page.expect_response(
                lambda response:
                    response.request.method == "POST"
                    and response.url.endswith(
                        f"/ui/equipment/{equipment_id}/status"
                    )
            ):
                checkbox.uncheck()

    # Reload page to verify the server-side status persists
    page.goto(f"{BASE_URL}/ui/equipment")

    row = row_with_cell(page, 1, equipment_id)

    if in_service:
        expect(row).to_contain_text("In Service")
        expect(row).not_to_contain_text("Out of Service")

    else:
        expect(row).to_contain_text("Out of Service")



# E2E Member B Test 1
def test_change_equipment_service_status(page: Page):
    """ Successfully change equipment service status, verify rental 
    restriction, restore service, and successfully rent the equipment."""

    # First create a new piece of equipment
    equipment_id = add_equipment_ui(page, "Bike", "Land Gear", 1)
    equipment_name = "Bike"

    # Verify it starts as In Service
    page.goto(f"{BASE_URL}/ui/equipment")
    row = row_with_cell(page, 1, equipment_id)
    expect(row).to_contain_text("In Service")

    # Mark it as Out of Service.
    set_service_status(page, equipment_id, equipment_name, in_service = False)
    page.goto(f"{BASE_URL}/ui/equipment")
    row = row_with_cell(page, 1, equipment_id)
    expect(row).to_contain_text("Out of Service")

    # Create a renter
    renter_id = add_renter_ui(page, "Jason", "jason@example.com")

    # Attempt to rent the Out of Service equipment
    checkout_ui(page, equipment_id, renter_id)

    # Verify the rental checkout is rejected
    expect(page.locator("p.error")).to_have_text(
        "This equipment is out of service and cannot be rented"
    )

    # No rental should have been created
    page.goto(f"{BASE_URL}/ui/rentals")

    expect(row_with_cell(page, 2, equipment_id)).to_have_count(0)

    # Restore the equipment to In Service 
    set_service_status(page, equipment_id, equipment_name, in_service = True)
    page.goto(f"{BASE_URL}/ui/equipment")
    row = row_with_cell(page, 1, equipment_id)

    # Verify the equipment is back to being In Service
    expect(row).to_contain_text("In Service")

    # Attempt a rental checkout again
    checkout_ui(page, equipment_id, renter_id)

    # Verify the rental was successfully created
    page.goto(f"{BASE_URL}/ui/rentals")
    rental_row = row_with_cell(page, 2, equipment_id)
    expect(rental_row).to_have_count(1)
    expect(rental_row.get_by_role("cell").nth(2)).to_have_text(renter_id)
    


# E2E Member B Test 2
def test_cannot_rent_equipment_with_nonexistent_renter(page: Page):
    """ A deleted Renter ID (or any number) can be used to rent out equipment. 
    Make sure rentals check to see if the Renter ID used actaully exists."""
    
    # Create equipment with one available unit
    equipment_id = add_equipment_ui(page, "Bike", "Land Gear", 1)

    # Create a renter and record their ID
    renter_id = add_renter_ui(page, "Sammy", "sammy@example.com")

    # Delete the renter in the Renters page
    page.goto(f"{BASE_URL}/ui/renters")
    renter_row = row_with_cell(page, 1, renter_id)
    renter_row.get_by_role("button", name="Delete").click()

    # Verify that the renter has been removed
    expect(row_with_cell(page, 1, renter_id)).to_have_count(0)

    # Attempt to rent the equipment using the deleted renter's ID
    page.goto(f"{BASE_URL}/ui/rentals")
    page.get_by_label("Equipment ID").fill(equipment_id)
    page.get_by_label("Renter ID").fill(renter_id)
    page.get_by_role("button", name = "Check Out").click()

    # Verify that the system rejects the checkout
    expect(page.locator("p.error")).to_have_text("The selected renter does not exist.")

    # Verify that no rental was created
    page.goto(f"{BASE_URL}/ui/rentals")

    rental_rows = page.get_by_role("row").filter(
        has=page.locator(
            "td:nth-child(2)",
            has_text=re.compile(rf"^{re.escape(equipment_id)}$")
        )
    )
    expect(rental_rows).to_have_count(0)

    # Verify that the available equipment unit-count is unchanged
    page.goto(f"{BASE_URL}/ui/equipment")
    available_cell = row_with_cell(page, 1, equipment_id).get_by_role("cell").nth(4)
    expect(available_cell).to_have_text("1")