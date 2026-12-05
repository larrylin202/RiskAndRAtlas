"""create accounts

Revision ID: 00b2ad09b825
Revises: ad9b5b867135
Create Date: 2026-11-27 23:34:03.291147

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '00b2ad09b825'
down_revision = 'ad9b5b867135'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('accounts',
    sa.Column('username', sa.Text, nullable=False),
    sa.Column('password', sa.Text, nullable=True),
    sa.Column('saved_locations', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.PrimaryKeyConstraint('username')
    )
    # ### end Alembic commands ###

def downgrade():
    op.drop_table('accounts')
    # ### end Alembic commands ###
