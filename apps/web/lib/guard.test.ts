import { beforeEach, expect, test, vi } from 'vitest';

vi.mock('next/headers', () => ({ cookies: vi.fn() }));
vi.mock('./session', () => ({ verifyToken: vi.fn(), COOKIE_NAME: 'session' }));
vi.mock('./users', () => ({ isArchived: vi.fn() }));

import { cookies } from 'next/headers';
import { getSession } from './guard';
import { verifyToken } from './session';
import { isArchived } from './users';

beforeEach(() => {
  vi.resetAllMocks();
});

test('getSession returns null when the user is archived', async () => {
  vi.mocked(cookies).mockResolvedValue({ get: () => ({ value: 'tok' }) } as never);
  vi.mocked(verifyToken).mockResolvedValue({ userId: 'u1', role: 'eleve' });
  vi.mocked(isArchived).mockResolvedValue(true);
  expect(await getSession()).toBeNull();
});

test('getSession returns the session for an active user', async () => {
  vi.mocked(cookies).mockResolvedValue({ get: () => ({ value: 'tok' }) } as never);
  vi.mocked(verifyToken).mockResolvedValue({ userId: 'u1', role: 'eleve' });
  vi.mocked(isArchived).mockResolvedValue(false);
  expect(await getSession()).toEqual({ userId: 'u1', role: 'eleve' });
});