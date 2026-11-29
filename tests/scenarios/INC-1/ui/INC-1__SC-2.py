# scenario-id: INC-1/SC-2
"""UI scenario: Neuen Abwesenheitsantrag speichern zeigt keinen 404-Fehler mehr.

After the fix the modal seeds the employee via /api/seed/employee before
posting, so a successful save shows the toast and no error box.  The PO
then-fields check error_text_present and visible.modal-error.

Interactions (in order):
  click@open-new-request-modal
  select@modal-type="homeoffice"
  type@modal-start-date="30.11.2024"
  type@modal-end-date="06.12.2024"
  type@modal-reason="Begründung für den Homeoffice-Antrag"
  (implicit submit via modal-submit)

Then:
  error_text_present equals true  → False after fix (no error shown)
  visible.modal-error exists true → modal-error element exists in DOM
"""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    # Seed employee so the app has data to work with
    page.request.post(f"{base_url}/api/seed/employee")

    # Navigate to dashboard (has the "Neuer Antrag" button)
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Interaction 1: open modal
    page.get_by_test_id("open-new-request-modal").click()
    page.wait_for_selector('[data-testid="modal-type"]')

    # Interaction 2: select type homeoffice
    page.get_by_test_id("modal-type").select_option("homeoffice")

    # Interaction 3: type start date
    page.get_by_test_id("modal-start-date").fill("2024-11-30")

    # Interaction 4: type end date
    page.get_by_test_id("modal-end-date").fill("2024-12-06")

    # Interaction 5: type reason
    page.get_by_test_id("modal-reason").fill("Begründung für den Homeoffice-Antrag")

    # Submit
    page.get_by_test_id("modal-submit").click()

    # Wait briefly for the fetch to complete
    page.wait_for_timeout(1500)

    # Collect results
    modal_error_visible = page.is_visible('[data-testid="modal-error"]')
    modal_error_text = ""
    try:
        modal_error_text = page.inner_text('[data-testid="modal-error"]').strip()
    except Exception:
        modal_error_text = ""

    error_text_present = len(modal_error_text) > 0

    screenshot(page, "INC-1/SC-2")

    print(json.dumps({
        "error_text_present": error_text_present,
        "visible": {
            "modal-error": modal_error_visible,
        },
    }))
