"""add stock_cooler to builds

Revision ID: c41f7d2e9a10
Revises: 2a560edad9d0
Create Date: 2026-12-29 22:45:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c41f7d2e9a10"
down_revision: str | Sequence[str] | None = "2a560edad9d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Saved builds can use the CPU's boxed cooler; existing builds don't."""
    with op.batch_alter_table("builds") as batch:
        batch.add_column(
            sa.Column("stock_cooler", sa.Boolean(), nullable=False, server_default=sa.false())
        )


def downgrade() -> None:
    with op.batch_alter_table("builds") as batch:
        batch.drop_column("stock_cooler")
