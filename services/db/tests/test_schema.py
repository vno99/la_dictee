"""Vérifie le schéma après migration. DATABASE_URL doit pointer sur la base."""
import os

import psycopg
import pytest

DSN = os.environ.get("DATABASE_URL")

pytestmark = pytest.mark.skipif(DSN is None, reason="DATABASE_URL absent")


def test_users_table_exists_with_role_constraint():
    with psycopg.connect(DSN) as conn:
        cols = conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'users'"
        ).fetchall()
        assert sorted(r[0] for r in cols) == [
            "archived_at",
            "created_at",
            "id",
            "password_hash",
            "role",
            "username",
        ]

        violations = conn.execute(
            "SELECT count(*) FROM pg_constraint WHERE conname = 'users_role_check'"
        ).fetchone()
        assert violations[0] == 1


def test_users_has_archived_at():
    with psycopg.connect(DSN) as conn:
        col = conn.execute(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = 'users' AND column_name = 'archived_at'"
        ).fetchone()
        assert col == ("timestamp with time zone",)