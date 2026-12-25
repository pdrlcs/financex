"""transacao: ciclo quitado pelo pagamento de gasto fixo

Revision ID: c3d4e5f6a7b8
Revises: b7e2c9d1f0a3
Create Date: 2026-10-26 07:00:00.000000

"""
from datetime import timedelta
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b7e2c9d1f0a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('transacao', sa.Column('gasto_fixo_year', sa.Integer(), nullable=True))
    op.add_column('transacao', sa.Column('gasto_fixo_month', sa.Integer(), nullable=True))

    # Backfill: cada pagamento existente quita o ciclo em que caiu sob o dia de
    # início vigente agora (mesma regra de app.services.ciclo.ciclo_de), ou seja,
    # o mês em que ele aparecia como pago até aqui.
    conn = op.get_bind()
    inicio_dia = conn.execute(
        sa.text("SELECT mes_inicio_dia FROM preferencias ORDER BY id LIMIT 1")
    ).scalar() or 1
    rows = conn.execute(
        sa.text("SELECT id, date FROM transacao WHERE gasto_fixo_id IS NOT NULL")
    ).all()
    for tx_id, d in rows:
        shifted = d - timedelta(days=inicio_dia - 1)
        idx = shifted.year * 12 + shifted.month - 1 + (1 if inicio_dia > 1 else 0)
        conn.execute(
            sa.text("UPDATE transacao SET gasto_fixo_year = :y, gasto_fixo_month = :m WHERE id = :id"),
            {"y": idx // 12, "m": idx % 12 + 1, "id": tx_id},
        )


def downgrade() -> None:
    op.drop_column('transacao', 'gasto_fixo_month')
    op.drop_column('transacao', 'gasto_fixo_year')
