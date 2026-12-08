# Equipment Rental Management (ERM)

A small Flask REST API for tracking equipment, renters, and rentals. Data is
stored **in memory** (plain Python objects, no database) and is reset every
time the app restarts. This project is meant to run before you've covered
databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Running with Docker

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (Docker Desktop on Windows/macOS)
- Python 3.10+ on the host, only needed for running the E2E tests
- Playwright for Python and the Chromium Browser, for browser-based testing

### Option A: build locally

The `Dockerfile` is at the **repository root** (one level above this folder),
so build from there:

```bash
# from the repo root
docker build -t cisc327-a4 .
docker run --rm -p 5000:5000 cisc327-a4
```

### Option B: use the public image

A prebuilt image is on Docker Hub:
[kyjvn/cisc327-a4](https://hub.docker.com/repository/docker/kyjvn/cisc327-a4/general).
No clone or build needed:

```bash
docker pull kyjvn/cisc327-a4
docker run --rm -p 5000:5000 kyjvn/cisc327-a4
```

### Stopping

Both `docker run` commands run in the foreground, and the app's logs (including
return reminders) print to the terminal. Press **Ctrl+C** to stop. `--rm`
deletes the container when it stops, so there is nothing to clean up.

### Exposed ports

| Container port | Host port | Used for |
|---|---|---|
| `5000` | `5000` | Flask app: Web UI (`/`, `/ui/*`) and JSON API |

`EXPOSE 5000` in the Dockerfile only documents the port; `-p 5000:5000` is what
makes it reachable at `http://127.0.0.1:5000` on the host. To use a different
host port, change the left side (e.g. `-p 8080:5000`), but note the E2E tests
expect port `5000`.

## E2E Tests (Playwright)

The E2E tests in `tests/e2e/` drive the Web UI in a real browser against a
running server at `http://127.0.0.1:5000`. They are **not** run by `pytest` in
CI (`--ignore=tests/e2e`), so run them by hand:

1. Start the app, either with Docker (above) or `python run.py`.
2. From `equipment-rental-management/`, install dependencies and the browser
   once:

   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. Run the tests:

   ```bash
   pytest tests/e2e
   # watch the browser: pytest tests/e2e --headed
   ```

Because the server keeps its in-memory data between test runs, records from
previous runs pile up. For a clean slate, stop the container (Ctrl+C) and run
the same `docker run --rm ...` command again. A clean slate is necessary for consistent test performance.

### Data does not persist

All data lives **in memory** inside the container's Python process. Stopping the
container (which also removes it, because of `--rm`) wipes all equipment,
renters, and rentals. There is no volume to mount because nothing is written to disk.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, with one line of JavaScript for the deposit checkboxes) to
add/delete equipment and renters, set deposit requirements, and check
equipment in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Equipment | `/ui/equipment` |
| Renters | `/ui/renters` |
| Rentals | `/ui/rentals` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Deposits

Equipment can be marked as **needs deposit**. The marking decides what a
checkout must include:

- **Marked:** the deposit must be greater than 0, otherwise the checkout is
  rejected with a `400`. The employee enters the amount; there are no fixed
  amounts or store policy built in.
- **Not marked:** the deposit must be 0 (or left blank). Any other amount is
  rejected with a `400`.

How to set the marking:

- **Per item:** tick the "Needs deposit" checkbox on the Equipment page.
- **Per category:** use "Set Deposit for a Category" on the Equipment page. The
  category must match exactly (`Hiking` and `hiking` are different categories).
  Items that are currently rented out are skipped and listed in the result
  message.
- **Locked while rented out:** the marking can't be changed, on or off, while
  any unit of that item is rented out. Return all units first. The API
  responds with `409`.

## Equipment Service Status 

Equipment can be marked as **in service** or **out of service**. This will 
allow employees to prevent damaged equipment from being rented out.

- **In Service:** Equipment can be checked out, provided that units are
  available and the other checkout requirements are satisfied.
- **Out of Service:** Equipment cannot be checked out. Attempts to rent it
  are rejected with a `409 Conflict` response.
- **Restoring Equipment:** Employees can mark equipment as in service again
  once it is ready to be rented.

How to change the status:

- **Through the Web UI:** Use the Service Status checkbox on the Equipment
  page to switch between "In Service" and "Out of Service".
- **Through the API:** Use `PATCH /equipment/<id>/status` with
  `{"is_available": false}` to mark equipment out of service or
  `{"is_available": true}` to restore it.

The service status applies to the entire equipment record rather than
individual physical units. For example, marking an equipment entry with five
units as out of service prevents all five units from being rented.

## Return Reminders

When started with `python run.py`, the app sends a return reminder to the
renter's email for every unreturned rental due that day. It checks once at
startup and then every 24 hours. Reminders go through `notification_service`,
so nothing is actually emailed.

- **Malformed rentals** (missing renter, blank email, or missing equipment) are
  not reminded. A warning is logged and shown on the Rentals page until
  dismissed with its **X** button.
- **Failed sends** are logged as errors; the check continues with the next
  rental.
- Reminders only start from `run.py`. Other entry points (e.g. `flask run`)
  must call `start_reminder_timer()` themselves.

## Entities

- **Equipment**: `id, name, category, total_units, available_units, is_available, needs_deposit`
- **Renter**: `id, name, email, membership_date`
- **Rental**: `id, equipment_id, renter_id, rental_date, due_date, return_date, deposit_amount, deposit_released`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/equipment` | List all equipment |
| POST | `/equipment` | Add an equipment item |
| GET | `/equipment/<id>` | Get one equipment item |
| PUT | `/equipment/<id>` | Update an equipment item |
| DELETE | `/equipment/<id>` | Delete an equipment item |
| PATCH | `/equipment/<id>/status` | Set equipment service status (`{"is_available": true}` for in service or `{"is_available": false}` for out of service) |
| GET | `/renters` | List all renters |
| POST | `/renters` | Create a renter |
| GET | `/renters/<id>` | Get one renter |
| PUT | `/renters/<id>` | Update a renter |
| DELETE | `/renters/<id>` | Delete a renter |
| PATCH | `/equipment/<id>/deposit` | Set whether the item needs a deposit (`{"needs_deposit": true}`); `409` if units are rented out |
| POST | `/equipment/deposit/bulk` | Set it for a whole category (`{"category": "Hiking", "needs_deposit": true}`); returns `{"updated": [ids], "skipped": [ids]}` |
| POST | `/rentals` | Check out equipment (`equipment_id`, `renter_id`, `deposit_amount`); the deposit must be > 0 if the item needs one and 0 if it doesn't |
| PUT | `/rentals/<id>/return` | Return rented equipment |
| GET | `/rentals?renter_id=&equipment_id=` | Look up rentals |

## UI Endpoints

| POST | `/ui/rentals/warnings/<rental_id>/dismiss` | Dismiss a reminder warning on the Rentals page (UI route; redirects to `/ui/rentals`) |

## Equipment Status Response Codes

| Status Code | Meaning |
|---|---|
| `200` | Equipment service status successfully updated |
| `400` | Invalid or missing `is_available` value |
| `404` | Equipment ID does not exist |
| `409` | Checkout attempted for equipment that is out of service |

## Tests

```bash
pytest
```

Deposit tests are in `tests/test_Kevin_Wang.py`. Return reminder and Web UI route tests are in `tests/test_a3_Kevin_Wang.py`.

