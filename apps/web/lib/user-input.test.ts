import { expect, test } from 'vitest';
import { parseNewUser, parsePassword } from './user-input';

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

test('parsePassword accepts a non-empty password', () => {
  expect(parsePassword({ password: 'secret' })).toEqual({ ok: true, password: 'secret' });
});

test('parsePassword rejects an empty password', () => {
  expect(parsePassword({ password: '' })).toEqual({ ok: false, error: 'champs requis' });
});

test('parsePassword rejects a missing password', () => {
  expect(parsePassword({})).toEqual({ ok: false, error: 'champs requis' });
});