import { beforeEach, expect, test, vi } from 'vitest';

vi.mock('@/lib/api-auth', () => ({ requireParentApi: vi.fn() }));
vi.mock('@/lib/users', () => ({
  listUsers: vi.fn(),
  createUser: vi.fn(),
  setPassword: vi.fn(),
  setArchived: vi.fn(),
  isArchived: vi.fn(),
}));

import { GET, POST } from './route';
import { requireParentApi } from '@/lib/api-auth';
import { createUser, listUsers } from '@/lib/users';

const parent = { userId: 'p1', role: 'parent' as const };

beforeEach(() => {
  vi.resetAllMocks();
});

function post(body: unknown): Request {
  return new Request('http://localhost/api/users', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
}

test('GET returns 401 without a parent session', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(null);
  expect((await GET()).status).toBe(401);
});

test('GET returns the pupil list for a parent', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(listUsers).mockResolvedValue([]);
  const res = await GET();
  expect(res.status).toBe(200);
  expect(await res.json()).toEqual([]);
});

test('POST returns 401 without a parent session', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(null);
  expect((await POST(post({ username: 'a', password: 'b' }))).status).toBe(401);
});

test('POST returns 400 for empty fields', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  expect((await POST(post({ username: '', password: '' }))).status).toBe(400);
});

test('POST returns 409 on duplicate username', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(createUser).mockRejectedValue(Object.assign(new Error('dup'), { code: '23505' }));
  expect((await POST(post({ username: 'a', password: 'b' }))).status).toBe(409);
});

test('POST returns 201 with the created pupil', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(createUser).mockResolvedValue({
    id: 'u1',
    username: 'a',
    role: 'eleve',
    archivedAt: null,
  });
  const res = await POST(post({ username: 'a', password: 'b' }));
  expect(res.status).toBe(201);
  expect(await res.json()).toEqual({ id: 'u1', username: 'a', role: 'eleve', archivedAt: null });
});