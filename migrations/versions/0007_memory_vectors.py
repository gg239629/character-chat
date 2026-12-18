"""Project cached embeddings into native PostgreSQL vectors."""
from alembic import op
from sqlalchemy import text

revision = '0007_memory_vectors'
down_revision = '0006_voice'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    if connection.dialect.name != 'postgresql':
        return
    connection.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
    connection.execute(text('ALTER TABLE chat_memory_embeddings ADD COLUMN IF NOT EXISTS embedding vector'))
    # Existing JSON remains available to SQLite and older cache readers.
    # Projection is lazy so a malformed legacy row cannot block deployment.


def downgrade():
    raise RuntimeError('Memory vectors require an explicit data migration')
