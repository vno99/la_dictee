import { beforeEach, expect, test, vi } from 'vitest';
import { getSession } from './guard';
import { requireParentApi } from './api-auth';

vi.mock('./guard', () => ({ getSession: vi.fn() }));

beforeEach(() => {
  vi.mocked(getSession).mockReset();
});

test('requireParentApi returns null without a session', async () => {
  vi.mocked(getSession).mockResolvedValue(null);
  expect(await requireParentApi()).toBeNull();
});

test('requireParentApi returns the session for a parent', async () => {
  const session = { userId: 'p1', role: 'parent' as const };
  vi.mocked(getSession).mockResolvedValue(session);
  expect(await requireParentApi()).toBe(session);
});

test('requireParentApi returns null for a pupil', async () => {
  vi.mocked(getSession).mockResolvedValue({ userId: 'e1', role: 'eleve' });
  expect(await requireParentApi()).toBeNull();
});