<script setup lang="ts">
import { BModal } from "bootstrap-vue-next";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { api } from "@/shared/api";
import AppTypeahead from "@/shared/AppTypeahead.vue";
import { errorMessage } from "@/shared/apiError";
import { useNotify } from "@/shared/notify";

type Ref = { id: number; name: string };

// Suggests one of the organization's published upcoming events for a calendar of another
// organization (a calendar entry request).
const props = defineProps<{ organizationId: number; calendarId: number }>();
const show = defineModel<boolean>({ default: false });

const { t } = useI18n();
const notify = useNotify();

const event = ref<Ref | null>(null);
const busy = ref(false);
const error = ref<string | null>(null);

watch(show, (value) => {
  if (!value) return;
  event.value = null;
  error.value = null;
});

async function fetchEvents(keyword: string): Promise<Ref[]> {
  const { data } = await api.GET("/bff/manage/organizations/{id}/calendar-entry-request-events", {
    params: { path: { id: props.organizationId }, query: { keyword } },
  });
  return data?.items ?? [];
}

async function save() {
  if (busy.value || !event.value) return;
  busy.value = true;
  error.value = null;

  const { data, error: err } = await api.POST(
    "/bff/manage/organizations/{id}/events/{event_id}/calendar-entry-requests",
    {
      params: { path: { id: props.organizationId, event_id: event.value.id } },
      body: { calendar_id: props.calendarId, inline: true },
    },
  );
  busy.value = false;

  if (data) {
    notify.success(data.message);
    show.value = false;
    return;
  }

  error.value = errorMessage(err, t("Error"));
}
</script>

<template>
  <BModal
    v-model="show"
    :title="t('Suggest event')"
    :ok-title="t('Send request')"
    :cancel-title="t('Cancel')"
    :ok-disabled="busy || !event"
    focus="#suggest_event"
    @ok.prevent="save"
  >
    <div v-if="error" class="alert alert-danger" role="alert" data-test="suggest-error">
      {{ error }}
    </div>
    <p>{{ t("Ask to add one of your published events to this calendar.") }}</p>
    <label class="form-label" for="suggest_event">{{ t("Event") }}</label>
    <AppTypeahead
      v-model="event"
      input-id="suggest_event"
      :fetch="fetchEvents"
      :placeholder="t('Event')"
    />
  </BModal>
</template>
