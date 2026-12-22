import { flushPromises } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/shared/boot", () => ({ boot: { base: "/", locale: "en", csrfToken: "x" } }));

const GET = vi.fn();
const POST = vi.fn();
vi.mock("@/shared/api", () => ({
  api: { GET: (...a: unknown[]) => GET(...a), POST: (...a: unknown[]) => POST(...a) },
}));

import { mountPage } from "../testing";
import CalendarEntryRequestCreatePage from "./CalendarEntryRequestCreatePage.vue";

const URL = "/manage/admin_unit/3/incoming_calendar_entry_requests";
const assign = vi.fn();

function answer() {
  GET.mockImplementation(async (path: string) =>
    path.endsWith("/requestable-calendars")
      ? { data: { items: [{ id: 9, name: "Sport", organization_id: 4, organization_name: "Other Crew" }] } }
      : { data: { event: { id: 8, name: "Konzert" }, list_url: "/list" } },
  );
}

const mount = () => mountPage(CalendarEntryRequestCreatePage, { organizationId: 3, eventId: 8 }, URL);

async function pick(wrapper: Awaited<ReturnType<typeof mount>>["wrapper"]) {
  await wrapper.find("#calendar").setValue("Sp");
  await vi.advanceTimersByTimeAsync(300);
  await flushPromises();
  await wrapper.find("[data-test=option]").trigger("click");
}

describe("CalendarEntryRequestCreatePage", () => {
  beforeEach(() => {
    [GET, POST, assign].forEach((f) => f.mockReset());
    vi.stubGlobal("location", { assign });
    vi.useFakeTimers();
    Element.prototype.scrollIntoView = vi.fn();
    document.body.innerHTML = "";
  });
  afterEach(() => vi.useRealTimers());

  it("sends the picked calendar and redirects", async () => {
    answer();
    POST.mockResolvedValue({ data: { redirect_url: "/list" } });
    const { wrapper } = await mount();

    await pick(wrapper);
    expect((wrapper.find("#calendar").element as HTMLInputElement).value).toBe("Sport (Other Crew)");
    await wrapper.find("[data-test=request-form]").trigger("submit");
    await flushPromises();

    expect(POST).toHaveBeenCalledWith(
      "/bff/manage/organizations/{id}/events/{event_id}/calendar-entry-requests",
      { params: { path: { id: 3, event_id: 8 } }, body: { calendar_id: 9, inline: false } },
    );
    expect(assign).toHaveBeenCalledWith("/list");
  });

  it("shows field and other errors", async () => {
    answer();
    POST.mockResolvedValueOnce({
      error: { errors: [{ loc: ["calendar_id"], msg: "Required" }, { loc: ["x"], msg: "Other" }] },
    });
    POST.mockResolvedValueOnce({ error: { message: "Already requested" } });
    const { wrapper } = await mount();

    await wrapper.find("[data-test=request-form]").trigger("submit");
    await flushPromises();
    expect(wrapper.find("[data-test=calendar-error]").text()).toBe("Required");
    expect(wrapper.find("[data-test=save-error]").text()).toBe("Other");

    await wrapper.find("[data-test=request-form]").trigger("submit");
    await flushPromises();
    expect(wrapper.find("[data-test=save-error]").text()).toBe("Already requested");
  });

  it("shows a load error", async () => {
    GET.mockResolvedValue({ error: { message: "Forbidden" } });
    const { wrapper } = await mount();

    expect(wrapper.find(".alert-danger").text()).toBe("Forbidden");
  });
});
