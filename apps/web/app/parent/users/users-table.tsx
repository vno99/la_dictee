'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import type { ManagedUser } from '@/lib/users';
import { userStateLabel } from '@/lib/user-state';

type Props = { users: ManagedUser[] };

export function UsersTable({ users }: Props) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  async function call(url: string, body?: unknown): Promise<boolean> {
    setError(null);
    const res = await fetch(url, {
      method: 'POST',
      headers: body === undefined ? undefined : { 'content-type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      setError(data.error ?? 'action impossible');
      return false;
    }
    router.refresh();
    return true;
  }

  return (
    <section>
      {error && <p role="alert">{error}</p>}

      <form
        onSubmit={async (event) => {
          event.preventDefault();
          const form = event.currentTarget;
          const data = new FormData(form);
          const ok = await call('/api/users', {
            username: data.get('username'),
            password: data.get('password'),
          });
          if (ok) form.reset();
        }}
      >
        <input name="username" placeholder="identifiant" required />
        <input name="password" type="password" placeholder="mot de passe" required />
        <button type="submit">Créer</button>
      </form>

      <table>
        <thead>
          <tr>
            <th>Identifiant</th>
            <th>État</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <td>{user.username}</td>
              <td>{userStateLabel(user.archivedAt)}</td>
              <td>
                <form
                  onSubmit={async (event) => {
                    event.preventDefault();
                    const data = new FormData(event.currentTarget);
                    await call(`/api/users/${user.id}/password`, {
                      password: data.get('password'),
                    });
                  }}
                >
                  <input name="password" type="password" placeholder="nouveau mot de passe" required />
                  <button type="submit">Réinitialiser</button>
                </form>
                {user.archivedAt === null ? (
                  <button onClick={() => call(`/api/users/${user.id}/archive`)}>Archiver</button>
                ) : (
                  <button onClick={() => call(`/api/users/${user.id}/restore`)}>Restaurer</button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}