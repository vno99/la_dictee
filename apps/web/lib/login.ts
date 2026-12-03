import pg from 'pg';
import { verifyPassword } from './auth';
import type { Session } from './session';

/**
 * Authentifie un couple (username, password) contre la table users.
 * Renvoie la session si les identifiants sont valides, sinon null.
 * Le message d'erreur est volontairement générique en amont (route /api/login).
 */
export async function authenticate(
  username: string,
  password: string
): Promise<Session | null> {
  const connectionString = process.env.DATABASE_URL;
  if (!connectionString) return null;

  const client = new pg.Client({ connectionString });
  await client.connect();
  try {
    const { rows } = await client.query(
      'SELECT id, password_hash, role FROM users WHERE username = $1 AND archived_at IS NULL',
      [username]
    );
    const user = rows[0];
    if (!user) return null;
    const ok = await verifyPassword(password, user.password_hash);
    if (!ok) return null;
    return { userId: user.id, role: user.role };
  } finally {
    await client.end();
  }
}