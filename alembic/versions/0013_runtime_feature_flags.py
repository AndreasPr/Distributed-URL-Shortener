"""Runtime restrictions and attributable, retention-protected change events.

Deployment creates flag state and history. PostgreSQL guards restrict
changes to event rows but do not isolate the database owner.
"""

import sqlalchemy as sa

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Install flag tables and PostgreSQL event guards without seeding flags."""
    op.create_table(
        "feature_flags",
        sa.Column("name", sa.String(40), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_by", sa.Uuid(as_uuid=False)),
    )
    op.create_table(
        "feature_flag_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("flag", sa.String(40), nullable=False),
        sa.Column("old_value", sa.Boolean(), nullable=False),
        sa.Column("new_value", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(200), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_feature_flag_events_flag_id", "feature_flag_events", ["flag", "id"]
    )
    if op.get_context().dialect.name == "postgresql":
        for table in ("feature_flags", "feature_flag_events"):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON TABLE {table} FROM PUBLIC")
            for role in ("anon", "authenticated"):
                op.execute(
                    (
                        f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles "
                        f"WHERE rolname = '{role}') THEN REVOKE ALL ON TABLE "
                        f"{table} FROM {role}; END IF; END $$"
                    )
                )
        op.execute(
            (
                "\nCREATE FUNCTION protect_feature_flag_events() "
                "RETURNS trigger\nLANGUAGE plpgsql SET search_path "
                "= pg_catalog, public AS $$\nBEGIN\n  IF TG_OP <> "
                "'DELETE' THEN\n    RAISE EXCEPTION 'Feature flag "
                "events are append-only';\n  END IF;\n  IF "
                "OLD.created_at >= CURRENT_TIMESTAMP - INTERVAL "
                "'30 days' OR NOT EXISTS\n    (SELECT 1 FROM "
                "public.feature_flag_events WHERE flag = OLD.flag "
                "AND id > OLD.id)\n  THEN\n    RAISE EXCEPTION "
                "'Feature flag event is protected from "
                "deletion';\n  END IF;\n  RETURN OLD;\nEND;\n$$;\n"
            )
        )
        op.execute(
            "REVOKE ALL ON FUNCTION protect_feature_flag_events() FROM PUBLIC"
        )
        op.execute(
            (
                "CREATE TRIGGER feature_flag_events_immutable "
                "BEFORE UPDATE OR DELETE ON feature_flag_events "
                "FOR EACH ROW EXECUTE FUNCTION "
                "protect_feature_flag_events()"
            )
        )
        op.execute(
            (
                "CREATE TRIGGER feature_flag_events_no_truncate "
                "BEFORE TRUNCATE ON feature_flag_events FOR EACH "
                "STATEMENT EXECUTE FUNCTION "
                "protect_feature_flag_events()"
            )
        )


def downgrade() -> None:
    """Remove event storage, its PostgreSQL function and all flag state."""
    op.drop_table("feature_flag_events")
    if op.get_context().dialect.name == "postgresql":
        op.execute("DROP FUNCTION protect_feature_flag_events()")
    op.drop_table("feature_flags")
