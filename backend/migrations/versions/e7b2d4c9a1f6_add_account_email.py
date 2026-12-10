"""add email to accounts

Revision ID: e7b2d4c9a1f6
Revises: c4f1a7d2e9b3
Create Date: 2026-12-08 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e7b2d4c9a1f6'
down_revision = 'c4f1a7d2e9b3'
branch_labels = None
depends_on = None


def upgrade():
    # nullable: existing accounts have no email; Postgres allows many NULLs under a unique constraint
    op.add_column('accounts', sa.Column('email', sa.Text(), nullable=True))
    op.create_unique_constraint('uq_accounts_email', 'accounts', ['email'])


def downgrade():
    op.drop_constraint('uq_accounts_email', 'accounts', type_='unique')
    op.drop_column('accounts', 'email')
