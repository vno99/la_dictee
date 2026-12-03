import { expect, test } from 'vitest';
import { userStateLabel } from './user-state';

test('userStateLabel is actif without archivedAt', () => {
  expect(userStateLabel(null)).toBe('actif');
});

test('userStateLabel is archivé with archivedAt', () => {
  expect(userStateLabel(new Date())).toBe('archivé');
});