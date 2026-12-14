"""Snapshot-bound media and image vectors for the running catalogue.

Revision ID: 20261203_retrieval
Revises: 20261128_catalogue
"""

from alembic import op

revision = "20261203_retrieval"
down_revision = "20261128_catalogue"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE catalogue_retrieval_bundles (
            bundle_id text PRIMARY KEY CHECK (bundle_id ~ '^sha256:[0-9a-f]{64}$'),
            catalogue_snapshot text NOT NULL REFERENCES catalogue_snapshots(snapshot_id),
            payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
            imported_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    op.execute("""
        CREATE TRIGGER catalogue_retrieval_immutable
        BEFORE UPDATE OR DELETE ON catalogue_retrieval_bundles
        FOR EACH ROW EXECUTE FUNCTION refuse_catalogue_snapshot_mutation()
    """)
    op.execute("""
        ALTER TABLE catalogue_head ADD COLUMN bundle_id text
        REFERENCES catalogue_retrieval_bundles(bundle_id)
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE catalogue_head DROP COLUMN bundle_id")
    op.execute("DROP TABLE catalogue_retrieval_bundles")
