import { flushPromises } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/shared/boot", () => ({ boot: { base: "/", locale: "en", csrfToken: "x" } }));

const GET = vi.fn();
const POST = vi.fn();
vi.mock("@/shared/api", () => ({
  api: { GET: (...a: unknown[]) => GET(...a), POST: (...a: unknown[]) => POST(...a) },
}));

import { mountPage } from "../testing";
import OutgoingCalendarEntryRequestPage from "./OutgoingCalendarEntryRequestPage.vue";

const URL = "/manage/admin_unit/3/outgoing_calendar_entry_request/5";
const assign = vi.fn();

const request = (over = {}) => ({
  data: {
    id: 5,
    event_id: 8,
    event_name: "Mein Event",
    calendar_id: 6,
    calendar_name: "Sport",
    organization_id: 4,
    organization_name: "Other Crew",
    review_status: 3,
    review_status_label: "Rejected",
    rejection_reason_label: "Duplicate",
    can_withdraw: true,
    list_url: "/list",
    audit: null,
    ...over,
  },
});

const mount = () =>
  mountPage(OutgoingCalendarEntryRequestPage, { organizationId: 3, id: 5 }, URL, { Cancel: "Cancel" });

const confirm = async () => {
  [...document.querySelectorAll<HTMLButtonElement>(".modal-footer button")]
    .find((b) => b.textContent?.trim() === "Withdraw")!
    .click();
  await flushPromises();
};

describe("OutgoingCalendarEntryRequestPage", () => {
  beforeEach(() => {
    [GET, POST, assign].forEach((f) => f.mockReset());
    vi.stubGlobal("location", { assign });
    document.body.innerHTML = "";
  });

  it("shows the request and withdraws it", async () => {
    GET.mockResolvedValue(request());
    POST.mockResolvedValueOnce({ error: { message: "Nope" } });
    POST.mockResolvedValueOnce({ data: { redirect_url: "/list" } });
    const { wrapper } = await mount();

    expect(wrapper.text()).toContain("Duplicate");
    expect(wrapper.find('a[href="/calendars/6"]').text()).toBe("Sport");

    await wrapper.find("[data-test=withdraw]").trigger("click");
    await flushPromises();
    await confirm();
    expect(document.querySelector("[data-test=confirm-error]")!.textContent!.trim()).toBe("Nope");
    await confirm();
    expect(assign).toHaveBeenCalledWith("/list");
  });

  it("hides withdraw without the permission and shows a load error", async () => {
    GET.mockResolvedValue(request({ can_withdraw: false, rejection_reason_label: null }));
    const { wrapper } = await mount();
    expect(wrapper.find("[data-test=withdraw]").exists()).toBe(false);

    GET.mockResolvedValue({ error: { message: "Gone" } });
    const failed = await mount();
    expect(failed.wrapper.find(".alert-danger").text()).toBe("Gone");
  });
});
