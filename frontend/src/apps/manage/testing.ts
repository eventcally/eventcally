import { flushPromises, mount } from "@vue/test-utils";
import { createBootstrap } from "bootstrap-vue-next";
import { afterEach } from "vitest";
import { defineComponent, type Component } from "vue";
import { createI18n } from "vue-i18n";
import { createMemoryHistory, createRouter } from "vue-router";
import en from "@/locales/en.json";

const Blank = defineComponent({ render: () => null });
const base = "/manage/admin_unit/:organizationId(\\d+)";

/** The routes the list / delete pages link to, with blank components. */
export const testRoutes = [
  { path: `${base}/event_organizers`, name: "event-organizers", component: Blank },
  { path: `${base}/event_organizer/create`, name: "event-organizer-create", component: Blank },
  { path: `${base}/event_organizer/:id/update`, name: "event-organizer-update", component: Blank },
  { path: `${base}/calendars`, name: "calendars", component: Blank },
  { path: `${base}/calendar/create`, name: "calendar-create", component: Blank },
  { path: `${base}/calendar/:id/update`, name: "calendar-update", component: Blank },
  { path: `${base}/event_places`, name: "event-places", component: Blank },
  { path: `${base}/event_place/create`, name: "event-place-create", component: Blank },
  { path: `${base}/event_place/:id/update`, name: "event-place-update", component: Blank },
  { path: `${base}/events`, name: "manage-events", component: Blank },
  { path: `${base}/event/:id/update`, name: "event-update", component: Blank },
  { path: `${base}/event/:id/delete`, name: "event-delete", component: Blank },
  { path: `${base}/incoming_event_references`, name: "incoming-event-references", component: Blank },
  { path: `${base}/incoming_event_reference/:id`, name: "incoming-event-reference", component: Blank },
  { path: `${base}/outgoing_event_references`, name: "outgoing-event-references", component: Blank },
  { path: `${base}/incoming_event_reference_requests`, name: "incoming-event-reference-requests", component: Blank },
  { path: `${base}/outgoing_event_reference_requests`, name: "outgoing-event-reference-requests", component: Blank },
  { path: `${base}/outgoing_event_reference_request/:id`, name: "outgoing-event-reference-request", component: Blank },
  { path: `${base}/incoming_event_reference_request/:id/review`, name: "event-reference-request-review", component: Blank },
  { path: `${base}/incoming_calendar_entry_requests`, name: "incoming-calendar-entry-requests", component: Blank },
  { path: `${base}/outgoing_calendar_entry_requests`, name: "outgoing-calendar-entry-requests", component: Blank },
  { path: `${base}/outgoing_calendar_entry_request/:id`, name: "outgoing-calendar-entry-request", component: Blank },
  { path: `${base}/incoming_calendar_entry_request/:id/review`, name: "calendar-entry-request-review", component: Blank },
  { path: `${base}/outgoing_organization_relations`, name: "outgoing-organization-relations", component: Blank },
  { path: `${base}/outgoing_organization_relation/create`, name: "outgoing-organization-relation-create", component: Blank },
  { path: `${base}/outgoing_organization_relation/:id/update`, name: "outgoing-organization-relation-update", component: Blank },
  { path: `${base}/incoming_organization_verification_requests`, name: "incoming-verification-requests", component: Blank },
  { path: `${base}/incoming_organization_verification_request/:id/review`, name: "verification-request-review", component: Blank },
  { path: `${base}/outgoing_organization_verification_requests`, name: "outgoing-verification-requests", component: Blank },
  { path: `${base}/outgoing_organization_verification_request/:id`, name: "outgoing-verification-request", component: Blank },
  { path: `${base}/organization_members`, name: "organization-members", component: Blank },
  { path: `${base}/organization_member_invitations`, name: "organization-member-invitations", component: Blank },
  { path: `${base}/organization_member_invitation/create`, name: "organization-member-invitation-create", component: Blank },
  { path: `${base}/organization_invitations`, name: "organization-invitations", component: Blank },
  { path: `${base}/organization_invitation/create`, name: "organization-invitation-create", component: Blank },
  { path: `${base}/organization_invitation/:id/update`, name: "organization-invitation-update", component: Blank },
  { path: `${base}/api_keys`, name: "organization-api-keys", component: Blank },
  { path: `${base}/api_key/create`, name: "organization-api-key-create", component: Blank },
  { path: `${base}/api_key/:id`, name: "organization-api-key", component: Blank },
  { path: `${base}/oauth2_clients`, name: "organization-oauth2-clients", component: Blank },
  { path: `${base}/oauth2_client/create`, name: "organization-oauth2-client-create", component: Blank },
  { path: `${base}/oauth2_client/:id`, name: "organization-oauth2-client", component: Blank },
  { path: `${base}/oauth2_client/:id/update`, name: "organization-oauth2-client-update", component: Blank },
  { path: `${base}/apps`, name: "apps", component: Blank },
  { path: `${base}/app/create`, name: "app-create", component: Blank },
  { path: `${base}/app/:id`, name: "app", component: Blank },
  { path: `${base}/app/:id/update`, name: "app-update", component: Blank },
  { path: `${base}/app/:appId/webhook_deliveries`, name: "webhook-deliveries", component: Blank },
  { path: `${base}/app/:appId/webhook_delivery/:id`, name: "webhook-delivery", component: Blank },
  { path: `${base}/app_installations`, name: "app-installations", component: Blank },
  { path: `${base}/app_installation/:id`, name: "app-installation", component: Blank },
  { path: `${base}/app_installations/install/:appId`, name: "app-install", component: Blank },
  { path: "/manage/organization/create", name: "organization-create", component: Blank },
];

const mounted: { unmount: () => void }[] = [];

// Teleported dropdowns and modals live in `document.body`: unmount after every test.
afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount());
  document.body.innerHTML = "";
});

/** Mounts a page of the manage app on a memory router at `url`. */
export async function mountPage(
  component: Component,
  props: Record<string, unknown>,
  url: string,
  messages: Record<string, string> = {},
) {
  const router = createRouter({ history: createMemoryHistory(), routes: testRoutes });
  router.push(url);
  await router.isReady();
  const wrapper = mount(component, {
    props,
    attachTo: document.body,
    global: {
      plugins: [
        router,
        createBootstrap(),
        createI18n({ legacy: false, locale: "en", messages: { en: { ...en, ...messages } } }),
      ],
    },
  });
  mounted.push(wrapper);
  await flushPromises();
  return { wrapper, router };
}
