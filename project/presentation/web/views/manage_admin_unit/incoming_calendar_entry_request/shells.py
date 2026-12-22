from flask import redirect, url_for
from flask_babel import gettext
from flask_security import auth_required

from project.application.queries import GetIncomingCalendarEntryRequestReviewQuery
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.presentation.web.views.manage_admin_unit import manage_admin_unit_bp
from project.presentation.web.views.manage_admin_unit.shell_views import (
    owned_object_or_abort,
    render_manage_shell,
)
from project.presentation.web.views.utils import (
    flash_message,
    manage_permission_required,
)


@manage_admin_unit_bp.route("/incoming_calendar_entry_requests")
@auth_required()
@manage_permission_required("incoming_calendar_entry_requests:read")
def incoming_calendar_entry_requests():
    return render_manage_shell(gettext("Incoming calendar requests"))


@manage_admin_unit_bp.route(
    "/incoming_calendar_entry_request/<int:calendar_entry_request_id>/review"
)
@auth_required()
@manage_permission_required("incoming_calendar_entry_requests:write")
def incoming_calendar_entry_request_review(calendar_entry_request_id):
    object = owned_object_or_abort(
        GetIncomingCalendarEntryRequestReviewQuery(id=calendar_entry_request_id),
        lambda object: object.calendar.organization.id,
    )
    if object.review_status == CalendarEntryRequestReviewStatus.verified:
        flash_message(
            gettext("Calendar request already verified."),
            url_for("main.event", event_id=object.event_id),
            gettext("View event"),
            "danger",
        )
        return redirect(url_for("manage_admin_unit.incoming_calendar_entry_requests"))

    return render_manage_shell(
        gettext(
            "Review %(model_display_name)s",
            model_display_name=gettext("Calendar entry request"),
        )
    )
