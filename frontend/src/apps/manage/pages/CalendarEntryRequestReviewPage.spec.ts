import { flushPromises } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/shared/boot", () => ({ boot: { base: "/", locale: "en", csrfToken: "x" } }));

const GET = vi.fn();
const POST = vi.fn();
vi.mock("@/shared/api", () => ({
  api: { GET: (...a: unknown[]) => GET(...a), POST: (...a: unknown[]) => POST(...a) },
}));
vi.mock("../components/ReviewEventCards.vue", () => ({
  default: { name: "ReviewEventCards", render: () => null },
}));

import { mountPage } from "../testing";
import CalendarEntryRequestReviewPage from "./CalendarEntryRequestReviewPage.vue";

const URL = "/manage/admin_unit/3/incoming_calendar_entry_request/5/review";
const BASE = "/bff/manage/organizations/{id}/incoming-calendar-entry-requests/{request_id}";
const assign = vi.fn();

const review = {
  data: {
    id: 5,
    review_status: "inbox",
    calendar: { id: 6, name: "Sport" },
    event: {},
    dates: [],
    rejection_reasons: [
      { value: 0, label: "No reason" },
      { value: 1, label: "Duplicate" },
    ],
    list_url: "/list",
  },
};

const mount = () =>
  mountPage(CalendarEntryRequestReviewPage, { organizationId: 3, id: 5 }, URL, { Cancel: "Cancel" });

const click = async (selector: string) => {
  document.querySelector<HTMLButtonElement>(selector)!.click();
  await flushPromises();
};

describe("CalendarEntryRequestReviewPage", () => {
  beforeEach(() => {
    [GET, POST, assign].forEach((f) => f.mockReset());
    vi.stubGlobal("location", { assign });
    document.body.innerHTML = "";
  });

  it("accepts the request", async () => {
    GET.mockResolvedValue(review);
    POST.mockResolvedValue({ data: { redirect_url: "/list" } });
    const { wrapper } = await mount();

    expect(wrapper.find("[data-test=requested-calendar] a").attributes("href")).toBe("/calendars/6");
    await click("[data-test=accept]");
    await click("[data-test=accept-confirm]");

    expect(POST).toHaveBeenCalledWith(`${BASE}/verify`, { params: { path: { id: 3, request_id: 5 } } });
    expect(assign).toHaveBeenCalledWith("/list");
  });

  it("rejects the request with a reason and shows the server error", async () => {
    GET.mockResolvedValue(review);
    POST.mockResolvedValue({ error: { message: "Nope" } });
    await mount();

    await click("[data-test=reject]");
    await click("[data-test=reject-confirm]");

    expect(POST).toHaveBeenCalledWith(`${BASE}/reject`, {
      params: { path: { id: 3, request_id: 5 } },
      body: { rejection_reason: null },
    });
    expect(document.querySelector("[data-test=reject-error]")!.textContent!.trim()).toBe("Nope");
  });

  it("shows a load error", async () => {
    GET.mockResolvedValue({ error: { message: "Gone" } });
    const { wrapper } = await mount();

    expect(wrapper.find(".alert-danger").text()).toBe("Gone");
  });
});
