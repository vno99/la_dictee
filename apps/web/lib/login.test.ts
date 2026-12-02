import { expect, test } from 'vitest';
import { authenticate } from './login';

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