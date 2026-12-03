import { expect, test } from 'vitest';
import pg from 'pg';
import { createUser, isArchived, listUsers, setArchived, setPassword } from './users';
import { authenticate } from './login';

const dsn = process.env.DATABASE_URL;

async function withClient<T>(fn: (client: pg.Client) => Promise<T>): Promise<T> {
  const client = new pg.Client({ connectionString: dsn });
  await client.connect();
  try {
    return await fn(client);
  } finally {
    await client.end();
  }
}

async function deleteUser(id: string): Promise<void> {
  await withClient((c) => c.query('DELETE FROM users WHERE id = $1', [id]));
}

test('createUser creates an active pupil that can log in and is listed', async () => {
  const username = `pupil-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const created = await createUser(username, 'changeme');
  try {
    expect(created.role).toBe('eleve');
    expect(created.archivedAt).toBeNull();

    const listed = await listUsers();
    expect(listed.some((u) => u.id === created.id && u.username === username)).toBe(true);

    const session = await authenticate(username, 'changeme');
    expect(session?.role).toBe('eleve');
  } finally {
    await deleteUser(created.id);
  }
});

test('setPassword replaces the password', async () => {
  const username = `pupil-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const created = await createUser(username, 'changeme');
  try {
    expect(await setPassword(created.id, 'nouveau')).toBe(true);
    expect(await authenticate(username, 'changeme')).toBeNull();
    expect((await authenticate(username, 'nouveau'))?.role).toBe('eleve');
  } finally {
    await deleteUser(created.id);
  }
});

test('archive blocks login and restore re-enables it', async () => {
  const username = `pupil-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const created = await createUser(username, 'changeme');
  try {
    expect(await setArchived(created.id, true)).toBe(true);
    expect(await authenticate(username, 'changeme')).toBeNull();

    const archived = (await listUsers()).find((u) => u.id === created.id);
    expect(archived?.archivedAt).toBeInstanceOf(Date);

    expect(await setArchived(created.id, false)).toBe(true);
    expect((await authenticate(username, 'changeme'))?.role).toBe('eleve');
  } finally {
    await deleteUser(created.id);
  }
});

test('setPassword and setArchived return false for a parent account', async () => {
  const parentId = await withClient(async (c) => {
    const { rows } = await c.query("SELECT id FROM users WHERE role = 'parent' LIMIT 1");
    return rows[0].id as string;
  });
  expect(await setPassword(parentId, 'changeme')).toBe(false);
  expect(await setArchived(parentId, true)).toBe(false);
});

test('isArchived reflects the archived state', async () => {
  const username = `pupil-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const created = await createUser(username, 'changeme');
  try {
    expect(await isArchived(created.id)).toBe(false);
    expect(await setArchived(created.id, true)).toBe(true);
    expect(await isArchived(created.id)).toBe(true);
  } finally {
    await deleteUser(created.id);
  }
});