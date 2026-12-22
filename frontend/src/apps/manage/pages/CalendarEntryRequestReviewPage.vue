<script setup lang="ts">
import { BOverlay } from "bootstrap-vue-next";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { components } from "@/api/schema";
import { api } from "@/shared/api";
import AppBreadcrumb from "@/shared/AppBreadcrumb.vue";
import { publicPages } from "@/shared/legacy";
import ReviewDecisionBar from "../components/ReviewDecisionBar.vue";
import ReviewEventCards from "../components/ReviewEventCards.vue";

type Review = components["schemas"]["CalendarEntryRequestReview"];

const props = defineProps<{ organizationId: number; id: number }>();

const { t } = useI18n();

const loading = ref(true);
const loadError = ref<string | null>(null);
const busy = ref(false);
const error = ref<string | null>(null);
const review = ref<Review | null>(null);

const title = computed(() =>
  t("Review %(model_display_name)s", { model_display_name: t("Calendar entry request") }),
);

async function load() {
  const { data, error: err } = await api.GET(
    "/bff/manage/organizations/{id}/incoming-calendar-entry-requests/{request_id}/review",
    { params: { path: { id: props.organizationId, request_id: props.id } } },
  );
  if (data) review.value = data;
  else loadError.value = err?.message ?? t("Error");
  loading.value = false;
}

async function decide(result: Promise<{ data?: { redirect_url: string }; error?: { message?: string } }>) {
  busy.value = true;
  error.value = null;
  const { data, error: err } = await result;
  if (data) {
    // The server flashed the success message; the list renders it. Keep the spinner.
    location.assign(data.redirect_url);
    return;
  }
  busy.value = false;
  error.value = err?.message ?? t("Error");
}

const path = () => ({ id: props.organizationId, request_id: props.id });

const accept = () =>
  decide(
    api.POST("/bff/manage/organizations/{id}/incoming-calendar-entry-requests/{request_id}/verify", {
      params: { path: path() },
    }),
  );

const reject = (reason: number | null) =>
  decide(
    api.POST("/bff/manage/organizations/{id}/incoming-calendar-entry-requests/{request_id}/reject", {
      params: { path: path() },
      body: { rejection_reason: reason },
    }),
  );

onMounted(load);
</script>

<template>
  <div>
    <AppBreadcrumb
      :items="[
        { label: t('Incoming calendar requests'), to: { name: 'incoming-calendar-entry-requests', params: { organizationId } } },
        { label: title },
      ]"
    />

    <div v-if="loadError" class="alert alert-danger" role="alert">{{ loadError }}</div>

    <BOverlay :show="loading || busy">
      <div v-if="review" class="mt-3 w-normal" data-test="review">
        <p data-test="requested-calendar">
          {{ t("Requested calendar") }}:
          <a :href="publicPages.calendar(review.calendar.id)">{{ review.calendar.name }}</a>
        </p>

        <ReviewEventCards :event="review.event" :dates="review.dates" />

        <ReviewDecisionBar
          :accept-label="t('Accept calendar request')"
          :reject-label="t('Reject calendar request')"
          :rejection-reasons="review.rejection_reasons"
          :busy="busy"
          :error="error"
          @accept="accept"
          @reject="reject"
          @reset="error = null"
        >
          <template #accept-fields>
            <p class="mb-0">
              {{ t("The event is added to the calendar %(calendar)s.", { calendar: review.calendar.name }) }}
            </p>
          </template>
        </ReviewDecisionBar>
      </div>
    </BOverlay>
  </div>
</template>
