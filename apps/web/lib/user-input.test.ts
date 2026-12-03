import { expect, test } from 'vitest';
import { parseNewUser } from './user-input';

test('parseNewUser accepts a valid username and password', () => {
  expect(parseNewUser({ username: 'alice', password: 'secret' })).toEqual({
    ok: true,
    username: 'alice',
    password: 'secret',
  });
});

test('parseNewUser rejects an empty username', () => {
  expect(parseNewUser({ username: '', password: 'secret' })).toEqual({
    ok: false,
    error: 'champs requis',
  });
});

test('parseNewUser rejects an empty password', () => {
  expect(parseNewUser({ username: 'alice', password: '' })).toEqual({
    ok: false,
    error: 'champs requis',
  });
});

test('parseNewUser rejects a non-object body', () => {
  expect(parseNewUser(null)).toEqual({ ok: false, error: 'champs requis' });
});