import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { createBootstrap } from "bootstrap-vue-next";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createI18n } from "vue-i18n";

vi.mock("@/shared/boot", () => ({ boot: { locale: "en", csrfToken: "x" } }));

const GET = vi.fn();
const POST = vi.fn();
vi.mock("@/shared/api", () => ({
  api: { GET: (...a: unknown[]) => GET(...a), POST: (...a: unknown[]) => POST(...a) },
}));
const notify = { success: vi.fn(), error: vi.fn() };
vi.mock("@/shared/notify", () => ({ useNotify: () => notify }));

import SuggestEventModal from "./SuggestEventModal.vue";

async function mountModal() {
  const wrapper = mount(SuggestEventModal, {
    props: { organizationId: 3, calendarId: 6, modelValue: false },
    attachTo: document.body,
    global: {
      plugins: [createBootstrap(), createI18n({ legacy: false, locale: "en", messages: { en: {} } })],
    },
  });
  await wrapper.setProps({ modelValue: true });
  await flushPromises();
  return wrapper;
}

const input = () => document.querySelector<HTMLInputElement>("#suggest_event")!;
const send = () =>
  [...document.querySelectorAll<HTMLButtonElement>(".modal-footer button")].find(
    (b) => b.textContent?.trim() === "Send request",
  )!;

async function pick() {
  input().value = "Ko";
  input().dispatchEvent(new Event("input"));
  await vi.advanceTimersByTimeAsync(300);
  await flushPromises();
  document.querySelector<HTMLButtonElement>("[data-test=option]")!.click();
  await flushPromises();
}

describe("SuggestEventModal", () => {
  enableAutoUnmount(afterEach);

  beforeEach(() => {
    [GET, POST, notify.success].forEach((f) => f.mockReset());
    GET.mockResolvedValue({ data: { items: [{ id: 8, name: "Konzert" }] } });
    vi.useFakeTimers();
    document.body.innerHTML = "";
  });
  afterEach(() => vi.useRealTimers());

  it("requests an entry for the picked event and shows a toast", async () => {
    POST.mockResolvedValue({ data: { message: "Requested" } });
    const wrapper = await mountModal();
    expect(send().disabled).toBe(true);

    await pick();
    send().click();
    await flushPromises();

    expect(POST).toHaveBeenCalledWith(
      "/bff/manage/organizations/{id}/events/{event_id}/calendar-entry-requests",
      { params: { path: { id: 3, event_id: 8 } }, body: { calendar_id: 6, inline: true } },
    );
    expect(notify.success).toHaveBeenCalledWith("Requested");
    expect(wrapper.emitted("update:modelValue")!.at(-1)).toEqual([false]);
  });

  it("keeps the modal open with the server error", async () => {
    POST.mockResolvedValue({ error: { message: "Already requested" } });
    await mountModal();

    await pick();
    send().click();
    await flushPromises();

    expect(document.querySelector("[data-test=suggest-error]")!.textContent!.trim()).toBe(
      "Already requested",
    );
  });
});
