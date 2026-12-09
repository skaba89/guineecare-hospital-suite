"""Payment idempotency key.

Revision ID: 0033_payment_idempotency
Revises: 0032_nullable_facility_rls
"""
from alembic import op
import sqlalchemy as sa

revision = "0033_payment_idempotency"
down_revision = "0032_nullable_facility_rls"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("payments") as batch:
        batch.add_column(sa.Column("idempotency_key", sa.String(128), nullable=True))
        batch.create_unique_constraint("uq_payment_invoice_idempotency", ["invoice_id", "idempotency_key"])

def downgrade():
    with op.batch_alter_table("payments") as batch:
        batch.drop_constraint("uq_payment_invoice_idempotency", type_="unique")
        batch.drop_column("idempotency_key")
