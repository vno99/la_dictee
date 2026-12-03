import { beforeEach, expect, test, vi } from 'vitest';

vi.mock('@/lib/api-auth', () => ({ requireParentApi: vi.fn() }));
vi.mock('@/lib/users', () => ({
  setPassword: vi.fn(),
  setArchived: vi.fn(),
}));

import { POST as resetPassword } from './password/route';
import { POST as archive } from './archive/route';
import { POST as restore } from './restore/route';
import { requireParentApi } from '@/lib/api-auth';
import { setArchived, setPassword } from '@/lib/users';

const parent = { userId: 'p1', role: 'parent' as const };
const params = { params: Promise.resolve({ id: 'u1' }) };

beforeEach(() => {
  vi.resetAllMocks();
});

function post(body?: unknown): Request {
  return new Request('http://localhost/api/users/u1/password', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

test('password returns 401 without a parent session', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(null);
  expect((await resetPassword(post({ password: 'x' }), params)).status).toBe(401);
});

test('password returns 400 for an empty password', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  expect((await resetPassword(post({ password: '' }), params)).status).toBe(400);
});

test('password returns 404 for an unknown pupil', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setPassword).mockResolvedValue(false);
  expect((await resetPassword(post({ password: 'x' }), params)).status).toBe(404);
});

test('password returns 204 on success', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setPassword).mockResolvedValue(true);
  expect((await resetPassword(post({ password: 'x' }), params)).status).toBe(204);
});

test('archive returns 401 without a parent session', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(null);
  expect((await archive(post(), params)).status).toBe(401);
});

test('archive returns 404 for an unknown pupil', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setArchived).mockResolvedValue(false);
  expect((await archive(post(), params)).status).toBe(404);
});

test('archive returns 204 on success', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setArchived).mockResolvedValue(true);
  expect((await archive(post(), params)).status).toBe(204);
});

test('restore returns 404 for an unknown pupil', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setArchived).mockResolvedValue(false);
  expect((await restore(post(), params)).status).toBe(404);
});

test('restore returns 204 on success', async () => {
  vi.mocked(requireParentApi).mockResolvedValue(parent);
  vi.mocked(setArchived).mockResolvedValue(true);
  expect((await restore(post(), params)).status).toBe(204);
});