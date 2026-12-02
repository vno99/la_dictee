import { expect, test } from 'vitest';
import { createSession, verifyToken } from './session';

test('createSession produces a token that verifies to the same session', async () => {
  const token = await createSession('user-1', 'parent');
  const s = await verifyToken(token);
  expect(s).toEqual({ userId: 'user-1', role: 'parent' });
});

test('verifyToken rejects a tampered token', async () => {
  const token = await createSession('user-1', 'eleve');
  expect(await verifyToken(token + 'x')).toBeNull();
});