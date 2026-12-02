import { expect, test } from 'vitest';
import { matcherFor } from './routing';

test('matcherFor maps protected prefixes to roles', () => {
  expect(matcherFor('/parent/import')).toBe('parent');
  expect(matcherFor('/eleve/dictation')).toBe('eleve');
  expect(matcherFor('/login')).toBeNull();
});