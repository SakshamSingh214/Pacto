
"""add organizations and ownership foreign keys

Revision ID: bc05da2bd3f2
Revises: e310dde6cc64
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "bc05da2bd3f2"
down_revision: Union[str, Sequence[str], None] = "e310dde6cc64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("name", name="uq_organizations_name"),
    )

    op.create_foreign_key(
        "fk_notifications_organization_id",
        "notifications",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_foreign_key(
        "fk_requests_organization_id",
        "requests",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_requests_organization_id",
        "requests",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_notifications_organization_id",
        "notifications",
        type_="foreignkey",
    )

    op.drop_table("organizations")
