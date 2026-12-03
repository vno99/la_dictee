"""Applique les migrations .sql (ordre lexicographique) dans une transaction,
puis insère le seed parent/eleve s'il est absent.

Variables d'environnement :
  DATABASE_URL         chaîne de connexion PostgreSQL (obligatoire)
  SEED_USERNAME_PARENT / SEED_USERNAME_ELEVE / SEED_PASSWORD : valeurs du seed
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import bcrypt
import psycopg

HERE = Path(__file__).resolve().parent
MIGRATIONS_DIR = HERE / "migrations"


def main() -> int:
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("DATABASE_URL manquant", file=sys.stderr)
        return 2

    parent_user = os.environ.get("SEED_USERNAME_PARENT", "parent")
    eleve_user = os.environ.get("SEED_USERNAME_ELEVE", "eleve")
    seed_password = os.environ.get("SEED_PASSWORD", "changeme")

    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not files:
        print(f"aucune migration dans {MIGRATIONS_DIR}", file=sys.stderr)
        return 1

    # Le contexte de connexion psycopg ouvre une transaction et la valide en
    # sortie de bloc (rollback automatique en cas d'exception).
    with psycopg.connect(dsn) as conn:
        for path in files:
            conn.execute(path.read_text(encoding="utf-8"))
            print(f"applied {path.name}")

        digest = bcrypt.hashpw(seed_password.encode("utf-8"), bcrypt.gensalt(10)).decode("ascii")
        for username, role in ((parent_user, "parent"), (eleve_user, "eleve")):
            conn.execute(
                "INSERT INTO users (username, password_hash, role) "
                "VALUES (%s, %s, %s) ON CONFLICT (username) DO NOTHING",
                [username, digest, role],
            )
            print(f"seeded {username} ({role})")

    print("migration terminée")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())