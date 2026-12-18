"""Deny Supabase Data API roles access to backend-owned application objects.

On supported PostgreSQL installations Alembic restricts grants for existing
roles. Operators must review access separately after rollback.
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Restrict grants when target roles exist without rewriting user rows."""
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute(
        (
            "\n    DO $hardening$\n    DECLARE\n      target "
            "text;\n      obj record;\n      app_tables text[] "
            ":= ARRAY['urls','analytics','api_keys','url_verdi"
            "cts',\n        'abuse_outbox','users','workspaces'"
            ",'workspace_members','workspace_invites',\n       "
            " 'alembic_version'];\n    BEGIN\n      IF NOT "
            "EXISTS (SELECT 1 FROM pg_roles WHERE rolname IN "
            "('anon','authenticated')) THEN\n        RETURN;\n "
            "     END IF;\n      -- PUBLIC grants are "
            "inherited by both roles; PostgreSQL has no DENY "
            "ACL.\n      FOR target IN SELECT rolname FROM "
            "pg_roles WHERE rolname IN "
            "('anon','authenticated')\n                    "
            "UNION ALL SELECT 'PUBLIC'\n      LOOP\n        "
            "FOR obj IN SELECT schemaname, tablename FROM "
            "pg_tables\n                   WHERE schemaname = "
            "current_schema() AND tablename = "
            "ANY(app_tables)\n        LOOP\n          EXECUTE "
            "format('REVOKE ALL PRIVILEGES ON TABLE %I.%I "
            "FROM %s',\n            obj.schemaname, "
            "obj.tablename,\n            CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n        END LOOP;\n        FOR obj IN\n    "
            "      SELECT DISTINCT n.nspname, s.relname FROM "
            "pg_class s\n          JOIN pg_namespace n ON "
            "n.oid = s.relnamespace\n          JOIN pg_depend "
            "d ON d.objid = s.oid AND d.deptype IN ('a','i')\n "
            "         JOIN pg_class t ON t.oid = d.refobjid\n  "
            "        WHERE s.relkind = 'S' AND n.nspname = "
            "current_schema()\n            AND t.relname = "
            "ANY(app_tables)\n        LOOP\n          EXECUTE "
            "format('REVOKE ALL PRIVILEGES ON SEQUENCE %I.%I "
            "FROM %s',\n            obj.nspname, "
            "obj.relname,\n            CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n        END LOOP;\n        FOR obj IN\n    "
            "      SELECT p.oid::regprocedure AS signature "
            "FROM pg_proc p\n          JOIN pg_namespace n ON "
            "n.oid = p.pronamespace\n          WHERE n.nspname "
            "= current_schema()\n            AND NOT EXISTS "
            "(SELECT 1 FROM pg_depend d WHERE d.classid = "
            "'pg_proc'::regclass\n                            "
            "AND d.objid = p.oid AND d.deptype = 'e')\n        "
            "LOOP\n          EXECUTE format('REVOKE ALL "
            "PRIVILEGES ON ROUTINE %s FROM %s',\n            "
            "obj.signature,\n            CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n        END LOOP;\n        -- Global "
            "defaults and schema additions must both be "
            "removed. Defaults\n        -- apply to objects "
            "created by this migration/object-owner role "
            "only.\n        EXECUTE format('ALTER DEFAULT "
            "PRIVILEGES REVOKE ALL ON TABLES FROM %s',\n       "
            "   CASE WHEN target = 'PUBLIC' THEN 'PUBLIC' "
            "ELSE quote_ident(target) END);\n        EXECUTE "
            "format('ALTER DEFAULT PRIVILEGES REVOKE ALL ON "
            "SEQUENCES FROM %s',\n          CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n        EXECUTE format('ALTER DEFAULT "
            "PRIVILEGES REVOKE ALL ON FUNCTIONS FROM %s',\n    "
            "      CASE WHEN target = 'PUBLIC' THEN 'PUBLIC' "
            "ELSE quote_ident(target) END);\n        EXECUTE "
            "format('ALTER DEFAULT PRIVILEGES IN SCHEMA %I "
            "REVOKE ALL ON TABLES FROM %s', "
            "current_schema(),\n          CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n        EXECUTE format('ALTER DEFAULT "
            "PRIVILEGES IN SCHEMA %I REVOKE ALL ON SEQUENCES "
            "FROM %s', current_schema(),\n          CASE WHEN "
            "target = 'PUBLIC' THEN 'PUBLIC' ELSE "
            "quote_ident(target) END);\n        EXECUTE "
            "format('ALTER DEFAULT PRIVILEGES IN SCHEMA %I "
            "REVOKE ALL ON FUNCTIONS FROM %s', "
            "current_schema(),\n          CASE WHEN target = "
            "'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(target) "
            "END);\n      END LOOP;\n    END $hardening$;\n    "
        )
    )


def downgrade() -> None:
    # Deliberately do not regrant privileges or disable RLS on rollback.
    """Leave security restrictions intact because prior grants are unknown."""
    pass
