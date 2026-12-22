"""calendar entry requests

Revision ID: a7d2c4e91b36
Revises: fe9c8b3bf08a
Create Date: 2026-12-22 10:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "a7d2c4e91b36"
down_revision = "fe9c8b3bf08a"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "calendar",
        sa.Column(
            "incoming_reference_requests_allowed",
            sa.Boolean(),
            server_default="0",
            nullable=False,
        ),
    )
    op.create_table(
        "calendarentryrequest",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("review_status", sa.Integer(), nullable=True),
        sa.Column("rejection_reason", sa.Integer(), nullable=True),
        sa.Column("calendar_id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("updated_by_id", sa.Integer(), nullable=True),
        sa.Column("created_by_app_installation_id", sa.Integer(), nullable=True),
        sa.Column("updated_by_app_installation_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["calendar_id"],
            ["calendar.id"],
            name=op.f("fk_calendarentryrequest_calendar_id_calendar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_app_installation_id"],
            ["app_installation.id"],
            name=op.f(
                "fk_calendarentryrequest_created_by_app_installation_id_app_installation"
            ),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["user.id"],
            name=op.f("fk_calendarentryrequest_created_by_id_user"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["event.id"],
            name=op.f("fk_calendarentryrequest_event_id_event"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_app_installation_id"],
            ["app_installation.id"],
            name=op.f(
                "fk_calendarentryrequest_updated_by_app_installation_id_app_installation"
            ),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["user.id"],
            name=op.f("fk_calendarentryrequest_updated_by_id_user"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendarentryrequest")),
        sa.UniqueConstraint(
            "calendar_id",
            "event_id",
            name=op.f("uq_calendarentryrequest_calendar_id"),
        ),
    )


def downgrade():
    op.drop_table("calendarentryrequest")
    op.drop_column("calendar", "incoming_reference_requests_allowed")
