"""table avis

Revision ID: 4e38c8390114
Revises: a23565de091c
Create Date: 2026-12-04 17:27:24.643811

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4e38c8390114'
down_revision: Union[str, Sequence[str], None] = 'a23565de091c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Table des avis : un seul par réservation, note entière de 1 à 5."""
    op.create_table('avis',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('reservation_id', sa.BigInteger(), nullable=False),
    sa.Column('note', sa.SmallInteger(), nullable=False),
    sa.Column('commentaire', sa.String(length=1000), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('note BETWEEN 1 AND 5', name='note_entre_1_et_5'),
    sa.ForeignKeyConstraint(['reservation_id'], ['reservations.id'], name='fk_avis_reservation'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('reservation_id', name='uq_avis_reservation')
    )


def downgrade() -> None:
    """Supprime la table avis (les avis déposés sont perdus)."""
    op.drop_table('avis')
