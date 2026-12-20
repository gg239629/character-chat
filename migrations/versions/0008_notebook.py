"""Keep private journal entries and bookmarks separate from character memory."""
from alembic import op
from backend.app.api.notebook import Day, Quote

revision = '0008_notebook'
down_revision = '0007_memory_vectors'
branch_labels = None
depends_on = None


def upgrade():
    for table in (Day.__table__, Quote.__table__):
        table.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError('Export the notebook before removing its tables')
