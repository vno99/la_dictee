// migrate.mjs — applique les migrations .sql (ordre lexicographique) dans une
// transaction, puis insère le seed parent/eleve s'il est absent.
// DATABASE_URL : chaîne de connexion PostgreSQL (obligatoire).
// SEED_USERNAME_PARENT / SEED_USERNAME_ELEVE / SEED_PASSWORD : valeurs du seed.
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import pg from 'pg';
import bcrypt from 'bcryptjs';

const here = dirname(fileURLToPath(import.meta.url));
const migrationsDir = join(here, 'migrations');

const { DATABASE_URL } = process.env;
if (!DATABASE_URL) {
  console.error('DATABASE_URL manquant');
  process.exit(2);
}

const parentUser = process.env.SEED_USERNAME_PARENT ?? 'parent';
const eleveUser = process.env.SEED_USERNAME_ELEVE ?? 'eleve';
const seedPassword = process.env.SEED_PASSWORD ?? 'changeme';

const files = readdirSync(migrationsDir)
  .filter((f) => f.endsWith('.sql'))
  .sort();

const client = new pg.Client({ connectionString: DATABASE_URL });
await client.connect();
try {
  await client.query('BEGIN');
  for (const f of files) {
    const sql = readFileSync(join(migrationsDir, f), 'utf8');
    await client.query(sql);
    console.log(`applied ${f}`);
  }

  const hash = await bcrypt.hash(seedPassword, 10);
  for (const [username, role] of [
    [parentUser, 'parent'],
    [eleveUser, 'eleve'],
  ]) {
    await client.query(
      `INSERT INTO users (username, password_hash, role)
       VALUES ($1, $2, $3)
       ON CONFLICT (username) DO NOTHING`,
      [username, hash, role]
    );
    console.log(`seeded ${username} (${role})`);
  }

  await client.query('COMMIT');
  console.log('migration terminée');
} catch (err) {
  await client.query('ROLLBACK');
  console.error(err);
  process.exit(1);
} finally {
  await client.end();
}