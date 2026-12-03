import { expect, test } from 'vitest';
import pg from 'pg';
import { authenticate } from './login';
import { hashPassword } from './auth';

const seedPassword = process.env.SEED_PASSWORD ?? 'changeme';

test('authenticate returns a session for correct seeded parent creds', async () => {
  const s = await authenticate('parent', seedPassword);
  expect(s?.role).toBe('parent');
});

test('authenticate returns null for wrong password', async () => {
  expect(await authenticate('parent', 'definitely-wrong')).toBeNull();
});

test('authenticate returns null for unknown user', async () => {
  expect(await authenticate('ghost', 'whatever')).toBeNull();
});

test('authenticate returns null for an archived pupil', async () => {
  const username = `archived-${Date.now()}`;
  const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  try {
    const hash = await hashPassword('changeme');
    await client.query(
      'INSERT INTO users (username, password_hash, role, archived_at) VALUES ($1, $2, $3, now())',
      [username, hash, 'eleve']
    );
    expect(await authenticate(username, 'changeme')).toBeNull();
  } finally {
    await client.query('DELETE FROM users WHERE username = $1', [username]);
    await client.end();
  }
});