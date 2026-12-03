import { expect, test } from 'vitest';
import { hashPassword, verifyPassword } from './auth';

test('hash is verifiable and rejects wrong password', async () => {
  const h = await hashPassword('secret123');
  expect(await verifyPassword('secret123', h)).toBe(true);
  expect(await verifyPassword('wrong', h)).toBe(false);
});