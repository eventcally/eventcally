<script setup lang="ts">
import CalendarEntryRequestsList from "../components/CalendarEntryRequestsList.vue";

defineProps<{ organizationId: number }>();
</script>

<template>
  <CalendarEntryRequestsList :organization-id="organizationId" :incoming="false" />
</template>
