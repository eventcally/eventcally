from project.application.queries.base import Query
from project.domain.types.object_id import ObjectId


class AnyCalendarAcceptsRequestsQuery(Query[bool]):
    """Whether any calendar of another organization can be requested."""

    exclude_admin_unit_id: ObjectId
