const { test, expect } = require("../fixtures");
const { screenshot, typeahead } = require("../fixtures/helpers");
const {
  createAdminUnit,
  createCalendar,
  createEvent,
  createIncomingCalendarEntryRequest,
} = require("../fixtures/flask");

test.describe("Calendar entry request", () => {
  test("creates from the event and withdraws", async ({ page, login }) => {
    await login();
    const adminUnitId = createAdminUnit();
    const otherId = createAdminUnit("test@test.de", "Other Crew");
    createCalendar(otherId, "Sport");
    const eventId = createEvent(adminUnitId);

    await page.goto(`/event/${eventId}/actions`);
    await page.getByRole("link", { name: /Kalenderaufnahme anfragen/ }).click();
    await expect(page).toHaveURL(/outgoing_calendar_entry_request\/create_for_event/);
    await typeahead(page, "calendar", "Spo", "Sport (Other Crew)");
    await screenshot(page, "create");
    await page.locator("#submit").click();
    await expect(page).toHaveURL(
      new RegExp(`/manage/admin_unit/${adminUnitId}/outgoing_calendar_entry_requests`)
    );
    await expect(page.locator("tbody tr")).toHaveCount(1);
    await screenshot(page, "outgoing");

    await page.locator("tbody .row-actions button").first().click();
    await page.getByRole("menuitem", { name: "Zurückziehen" }).click();
    await page.getByRole("dialog").getByRole("button", { name: "Zurückziehen" }).click();
    await expect(page.locator("tbody tr")).toHaveCount(0);
  });

  test("accepts an incoming request", async ({ page, login }) => {
    await login();
    const adminUnitId = createAdminUnit();
    const { calendar_id: calendarId } = createIncomingCalendarEntryRequest(adminUnitId);

    await page.goto(`/manage/admin_unit/${adminUnitId}/incoming_calendar_entry_requests`);
    await expect(page.locator("tbody tr")).toHaveCount(1);
    await screenshot(page, "incoming");
    await page.locator("tbody .row-actions button").first().click();
    await page.getByRole("menuitem", { name: "Anfrage prüfen" }).click();
    await expect(page).toHaveURL(/incoming_calendar_entry_request\/\d+\/review/);
    await screenshot(page, "review");

    await page.locator("[data-test=accept]").click();
    await page.locator("[data-test=accept-confirm]").click();
    await expect(page).toHaveURL(/incoming_calendar_entry_requests/);

    await page.goto(`/calendars/${calendarId}`);
    await expect(page.locator("[data-test=dates] .card").first()).toBeVisible();
  });

  test("suggests an event on the public calendar page", async ({ page, login }) => {
    await login();
    const adminUnitId = createAdminUnit();
    const otherId = createAdminUnit("test@test.de", "Other Crew");
    const calendarId = createCalendar(otherId, "Sport");
    createEvent(adminUnitId);

    await page.goto(`/calendars/${calendarId}`);
    await page.locator("[data-test=suggest]").click();
    await typeahead(page, "suggest_event", "Na", "Name");
    await screenshot(page, "suggest");
    await page.getByRole("button", { name: "Anfrage senden" }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);

    await page.goto(`/manage/admin_unit/${adminUnitId}/outgoing_calendar_entry_requests`);
    await expect(page.locator("tbody tr")).toHaveCount(1);
  });

  test("requests a calendar entry while creating an event", async ({ page, login }) => {
    await login();
    const adminUnitId = createAdminUnit();
    const otherId = createAdminUnit("test@test.de", "Other Crew");
    createCalendar(otherId, "Sport");
    const eventId = createEvent(adminUnitId);

    await page.goto(`/manage/admin_unit/${adminUnitId}/event/create?template_id=${eventId}`);
    await page.locator("#calendar_request_search").pressSequentially("Spo");
    await page.locator("[data-test=option]", { hasText: "Sport (Other Crew)" }).click();
    await expect(page.getByLabel("Sport (Other Crew)")).toBeChecked();
    await expect(page.locator("#calendar_request_search")).toHaveValue("");
    // No full page screenshot here: it leaves a long page scrolling while clicking.
    await page.locator("#submit").click();
    await expect(page).toHaveURL(/\/event\/\d+\/actions/);

    await page.goto(`/manage/admin_unit/${adminUnitId}/outgoing_calendar_entry_requests`);
    await expect(page.locator("tbody tr")).toHaveCount(1);
  });
});
