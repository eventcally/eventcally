import { flushPromises } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/shared/boot", () => ({ boot: { base: "/", locale: "en", csrfToken: "x" } }));

const GET = vi.fn();
const POST = vi.fn();
vi.mock("@/shared/api", () => ({
  api: { GET: (...a: unknown[]) => GET(...a), POST: (...a: unknown[]) => POST(...a) },
}));

const notify = { success: vi.fn(), error: vi.fn() };
vi.mock("@/shared/notify", () => ({ useNotify: () => notify }));

import { mountPage } from "../testing";
import IncomingCalendarEntryRequestsPage from "../pages/IncomingCalendarEntryRequestsPage.vue";
import OutgoingCalendarEntryRequestsPage from "../pages/OutgoingCalendarEntryRequestsPage.vue";

const IN = "/manage/admin_unit/3/incoming_calendar_entry_requests";
const OUT = "/manage/admin_unit/3/outgoing_calendar_entry_requests";
const IN_URL = "/bff/manage/organizations/{id}/incoming-calendar-entry-requests";
const OUT_URL = "/bff/manage/organizations/{id}/outgoing-calendar-entry-requests";
const WITHDRAW_URL = `${OUT_URL}/{request_id}/withdraw`;
const MESSAGES = { Cancel: "Cancel" };

const row = (over = {}) => ({
  id: 5,
  event_id: 8,
  event_name: "Mein Event",
  calendar_id: 6,
  calendar_name: "Sport",
  organization_id: 4,
  organization_name: "Other Crew",
  review_status: 1,
  review_status_label: "Inbox",
  created_at: "2026-11-04T10:00:00Z",
  can_review: true,
  can_withdraw: false,
  ...over,
});
const page = (items: object[], over = {}) => ({
  data: {
    items,
    page: 1,
    per_page: 50,
    total: items.length,
    pages: 1,
    can_write: true,
    review_status_choices: [
      { value: -1, label: "All" },
      { value: 1, label: "Inbox" },
      { value: 3, label: "Rejected" },
    ],
    ...over,
  },
});
const open = async (wrapper: { find: (s: string) => { trigger: (e: string) => Promise<void> } }) => {
  await wrapper.find(".row-actions button").trigger("click");
  await flushPromises();
};
const items = () => [...document.querySelectorAll<HTMLAnchorElement>(".dropdown-item")];
const labels = () => items().map((i) => i.textContent?.trim());

beforeEach(() => {
  GET.mockReset();
  POST.mockReset();
  notify.success.mockReset();
  document.body.innerHTML = "";
});

describe("incoming calendar requests", () => {
  it("lists the requests with review and view event actions", async () => {
    GET.mockResolvedValue(page([row()]));
    const { wrapper } = await mountPage(IncomingCalendarEntryRequestsPage, { organizationId: 3 }, IN, MESSAGES);

    expect(GET).toHaveBeenCalledWith(IN_URL, {
      params: { path: { id: 3 }, query: { page: 1, review_status: undefined } },
    });
    expect(wrapper.find(".breadcrumb").text()).toContain("Incoming calendar requests");
    expect(wrapper.find("table").text()).toContain("Sport");

    await open(wrapper);
    expect(labels()).toEqual(["Review request", "View event"]);
    expect(items()[0].getAttribute("href")).toBe(
      "/manage/admin_unit/3/incoming_calendar_entry_request/5/review",
    );
  });

  it("does not offer a review of a verified request and filters by status", async () => {
    GET.mockResolvedValue(page([row({ can_review: false })]));
    const { wrapper, router } = await mountPage(
      IncomingCalendarEntryRequestsPage,
      { organizationId: 3 },
      `${IN}?review_status=3`,
      MESSAGES,
    );

    expect(GET).toHaveBeenCalledWith(IN_URL, {
      params: { path: { id: 3 }, query: { page: 1, review_status: 3 } },
    });
    await open(wrapper);
    expect(labels()).toEqual(["View event"]);

    await wrapper.find("#review_status").setValue(1);
    await wrapper.find("[data-test=filters-form]").trigger("submit");
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({ review_status: "1" });

    await wrapper.find("#review_status").setValue(-1);
    await wrapper.find("[data-test=filters-form]").trigger("submit");
    await flushPromises();
    await router.push(`${IN}?review_status=3`);
    await flushPromises();
    await wrapper.find("[data-test=filters-reset]").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({});
  });
});

describe("outgoing calendar requests", () => {
  it("offers view and withdraw and reloads after withdrawing", async () => {
    GET.mockResolvedValue(page([row({ can_review: false, can_withdraw: true })]));
    POST.mockResolvedValue({ data: { message: "Withdrawn" }, response: { ok: true } });
    const { wrapper } = await mountPage(OutgoingCalendarEntryRequestsPage, { organizationId: 3 }, OUT, MESSAGES);

    expect(GET).toHaveBeenCalledWith(OUT_URL, {
      params: { path: { id: 3 }, query: { page: 1, review_status: undefined } },
    });
    await open(wrapper);
    expect(labels()).toEqual(["View", "Withdraw"]);

    items()[1].click();
    await flushPromises();
    const confirm = [...document.querySelectorAll<HTMLButtonElement>(".modal-footer button")].find(
      (b) => b.textContent?.trim() === "Withdraw",
    );
    confirm!.click();
    await flushPromises();

    expect(POST).toHaveBeenCalledWith(WITHDRAW_URL, {
      params: { path: { id: 3, request_id: 5 } },
      body: { inline: true },
    });
    expect(notify.success).toHaveBeenCalledWith("Withdrawn");
    expect(GET).toHaveBeenCalledTimes(2);
  });

  it("goes back a page when the last row of a page was withdrawn", async () => {
    GET.mockResolvedValueOnce(page([row({ can_withdraw: true })], { total: 51, pages: 2 }));
    GET.mockResolvedValue(page([]));
    POST.mockResolvedValue({ data: { message: "Withdrawn" }, response: { ok: true } });
    const { wrapper, router } = await mountPage(
      OutgoingCalendarEntryRequestsPage,
      { organizationId: 3 },
      `${OUT}?page=2`,
      MESSAGES,
    );

    await open(wrapper);
    items()[1].click();
    await flushPromises();
    [...document.querySelectorAll<HTMLButtonElement>(".modal-footer button")]
      .find((b) => b.textContent?.trim() === "Withdraw")!
      .click();
    await flushPromises();

    expect(router.currentRoute.value.query.page).toBe("1");
  });
});
