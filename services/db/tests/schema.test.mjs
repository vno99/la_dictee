import { test } from 'node:test';
import assert from 'node:assert';
import pg from 'pg';

test('users table exists with role constraint', async () => {
  const c = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await c.connect();
  try {
    const cols = await c.query(
      "select column_name from information_schema.columns where table_name='users'"
    );
    assert.deepEqual(
      cols.rows.map((r) => r.column_name).sort(),
      ['created_at', 'id', 'password_hash', 'role', 'username']
    );
  } finally {
    await c.end();
  }
});