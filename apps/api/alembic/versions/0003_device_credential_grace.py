"""device credential grace period and last use (PLT-03)"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None
COLUMNS = ("expires_at", "last_used_at")

def upgrade():
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("device_credentials")}
    with op.batch_alter_table("device_credentials") as batch:
        for name in COLUMNS:
            if name not in existing: batch.add_column(sa.Column(name, sa.DateTime(timezone=True), nullable=True))

def downgrade():
    with op.batch_alter_table("device_credentials") as batch:
        for name in COLUMNS: batch.drop_column(name)
