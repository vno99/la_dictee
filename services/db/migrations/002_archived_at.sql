-- 002_archived_at: archivage réversible des comptes élèves.
ALTER TABLE users ADD COLUMN IF NOT EXISTS archived_at timestamptz NULL;