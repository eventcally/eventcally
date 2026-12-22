<script setup lang="ts">
import { BButton, BOverlay, BSpinner } from "bootstrap-vue-next";
import { computed, nextTick, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { components } from "@/api/schema";
import { api } from "@/shared/api";
import AppBreadcrumb from "@/shared/AppBreadcrumb.vue";
import AppTypeahead from "@/shared/AppTypeahead.vue";
import { toFieldErrors } from "@/shared/fieldErrors";

type RequestForm = components["schemas"]["CalendarEntryRequestForm"];
type Ref = { id: number; name: string };

const props = defineProps<{ organizationId: number; eventId: number }>();

const { t } = useI18n();

const FIELDS = ["calendar_id"];

const loading = ref(true);
const loadError = ref<string | null>(null);
const saving = ref(false);
const saveError = ref<string | null>(null);
const requestForm = ref<RequestForm | null>(null);

const calendar = ref<Ref | null>(null);
const errors = ref<Record<string, string>>({});

const title = computed(() =>
  t("Create %(model_display_name)s", {
    model_display_name: t("Calendar entry request"),
  }),
);

async function load() {
  const { data, error } = await api.GET(
    "/bff/manage/organizations/{id}/events/{event_id}/calendar-entry-request-form",
    { params: { path: { id: props.organizationId, event_id: props.eventId } } },
  );
  loading.value = false;

  if (!data) {
    loadError.value = error?.message ?? t("Error");
    return;
  }

  requestForm.value = data;
}

async function fetchCalendars(keyword: string): Promise<Ref[]> {
  const { data } = await api.GET(
    "/bff/manage/organizations/{id}/events/{event_id}/requestable-calendars",
    {
      params: {
        path: { id: props.organizationId, event_id: props.eventId },
        query: { keyword },
      },
    },
  );
  return (data?.items ?? []).map((item) => ({
    id: item.id,
    name: `${item.name} (${item.organization_name})`,
  }));
}

async function scrollToFirstInvalid() {
  await nextTick();
  document.querySelector(".invalid-feedback")?.scrollIntoView({ block: "center" });
}

async function save() {
  if (saving.value || !requestForm.value) return;

  saving.value = true;
  saveError.value = null;
  errors.value = {};

  const { data, error } = await api.POST(
    "/bff/manage/organizations/{id}/events/{event_id}/calendar-entry-requests",
    {
      params: { path: { id: props.organizationId, event_id: props.eventId } },
      body: { calendar_id: calendar.value?.id ?? null, inline: false },
    },
  );

  if (data) {
    // The server flashed the success message; the list renders it. Keep the spinner.
    location.assign(data.redirect_url);
    return;
  }

  saving.value = false;

  if (error && "errors" in error) {
    const mapped = toFieldErrors(error.errors, FIELDS);
    errors.value = mapped.byKey;
    if (mapped.unmatched.length) saveError.value = mapped.unmatched.join(" ");
    await scrollToFirstInvalid();
  } else {
    // E.g. the calendar has already been asked for this event.
    saveError.value = error?.message ?? t("Error");
  }
}

onMounted(load);
</script>

<template>
  <div>
    <div v-if="saveError" class="alert alert-danger" role="alert" data-test="save-error">
      {{ saveError }}
    </div>

    <AppBreadcrumb
      :items="[
        {
          label: t('Outgoing calendar requests'),
          to: { name: 'outgoing-calendar-entry-requests', params: { organizationId } },
        },
        { label: title },
      ]"
    />

    <div v-if="loadError" class="alert alert-danger" role="alert">
      {{ loadError }}
    </div>

    <BOverlay :show="loading">
      <form v-if="requestForm" data-test="request-form" @submit.prevent="save">
        <p>
          {{
            t("Ask another organization to add your event %(event)s to one of its calendars.", {
              event: requestForm.event.name,
            })
          }}
        </p>

        <div class="mb-3">
          <label class="form-label" for="calendar">{{ t("Calendar") }} *</label>
          <AppTypeahead
            v-model="calendar"
            input-id="calendar"
            :fetch="fetchCalendars"
            :placeholder="t('Calendar')"
          />
          <div
            v-if="errors.calendar_id"
            class="invalid-feedback d-block"
            data-test="calendar-error"
          >
            {{ errors.calendar_id }}
          </div>
        </div>

        <BButton id="submit" type="submit" variant="primary" :disabled="saving">
          <BSpinner v-if="saving" small />
          {{ t("Create") }}
        </BButton>
      </form>
    </BOverlay>
  </div>
</template>
