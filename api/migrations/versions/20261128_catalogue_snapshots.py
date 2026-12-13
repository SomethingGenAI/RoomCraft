"""Immutable catalogue snapshots and an atomically replaceable current pointer.

Revision ID: 20261128_catalogue
Revises: None
"""

from alembic import op

revision = "20261128_catalogue"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE catalogue_snapshots (
            snapshot_id text PRIMARY KEY CHECK (snapshot_id ~ '^sha256:[0-9a-f]{64}$'),
            payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
            imported_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    op.execute("""
        CREATE FUNCTION refuse_catalogue_snapshot_mutation() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Catalogue snapshots are immutable';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER catalogue_snapshots_immutable
        BEFORE UPDATE OR DELETE ON catalogue_snapshots
        FOR EACH ROW EXECUTE FUNCTION refuse_catalogue_snapshot_mutation()
    """)
    op.execute("""
        CREATE TABLE catalogue_head (
            singleton boolean PRIMARY KEY DEFAULT TRUE CHECK (singleton),
            snapshot_id text REFERENCES catalogue_snapshots(snapshot_id),
            updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    op.execute("INSERT INTO catalogue_head (singleton) VALUES (TRUE)")


def downgrade() -> None:
    op.execute("DROP TABLE catalogue_head")
    op.execute("DROP TABLE catalogue_snapshots")
    op.execute("DROP FUNCTION refuse_catalogue_snapshot_mutation()")
