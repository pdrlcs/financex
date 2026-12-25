"""preferencias: mes_inicio_dia (mês financeiro configurável)

Revision ID: b7e2c9d1f0a3
Revises: a1b2c3d4e5f6
Create Date: 2026-10-26 06:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2c9d1f0a3'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'preferencias',
        sa.Column('mes_inicio_dia', sa.Integer(), server_default='1', nullable=False),
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    # Linha única com o default (1 = mês-calendário, comportamento anterior).
    op.execute("INSERT INTO preferencias (mes_inicio_dia, active) VALUES (1, true)")


def downgrade() -> None:
    op.drop_table('preferencias')
