"""enable row level security on accounts, match model nullability

Revision ID: c4f1a7d2e9b3
Revises: 00b2ad09b825
Create Date: 2026-12-08 11:20:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'c4f1a7d2e9b3'
down_revision = '00b2ad09b825'
branch_labels = None
depends_on = None


def upgrade():
    # accounts was created after the earlier RLS migration (ad9b5b867135), so it was still
    # readable by anyone holding the Supabase anon key. Same fix: RLS with no policies.
    op.execute("ALTER TABLE accounts ENABLE ROW LEVEL SECURITY")
    # the Account model declares these NOT NULL; the create-table migration left them nullable
    op.alter_column('accounts', 'password', existing_type=sa.Text(), nullable=False)
    op.alter_column('accounts', 'saved_locations', existing_type=postgresql.JSONB(astext_type=sa.Text()), nullable=False)


def downgrade():
    op.alter_column('accounts', 'saved_locations', existing_type=postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    op.alter_column('accounts', 'password', existing_type=sa.Text(), nullable=True)
    op.execute("ALTER TABLE accounts DISABLE ROW LEVEL SECURITY")
