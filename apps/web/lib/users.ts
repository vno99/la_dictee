import pg from 'pg';
import { hashPassword } from './auth';
import type { Role } from './session';

/** Un compte tel que géré depuis l'espace parent. */
export type ManagedUser = {
  id: string;
  username: string;
  role: Role;
  archivedAt: Date | null;
};

type Row = {
  id: string;
  username: string;
  role: Role;
  archived_at: Date | null;
};

function toManagedUser(row: Row): ManagedUser {
  return {
    id: row.id,
    username: row.username,
    role: row.role,
    archivedAt: row.archived_at,
  };
}

async function withClient<T>(fn: (client: pg.Client) => Promise<T>): Promise<T> {
  const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  try {
    return await fn(client);
  } finally {
    await client.end();
  }
}

/** Liste les élèves, archivés inclus. Les comptes parent ne sont pas gérés ici. */
export async function listUsers(): Promise<ManagedUser[]> {
  return withClient(async (client) => {
    const { rows } = await client.query<Row>(
      "SELECT id, username, role, archived_at FROM users WHERE role = 'eleve' ORDER BY username"
    );
    return rows.map(toManagedUser);
  });
}

/** Crée un élève actif. L'unicité du username remonte une erreur. */
export async function createUser(username: string, password: string): Promise<ManagedUser> {
  const digest = await hashPassword(password);
  return withClient(async (client) => {
    const { rows } = await client.query<Row>(
      "INSERT INTO users (username, password_hash, role) "
        + "VALUES ($1, $2, 'eleve') "
        + "RETURNING id, username, role, archived_at",
      [username, digest]
    );
    return toManagedUser(rows[0]);
  });
}

/** Remplace le mot de passe d'un élève. Renvoie false si l'id n'est pas un élève. */
export async function setPassword(userId: string, password: string): Promise<boolean> {
  const digest = await hashPassword(password);
  return withClient(async (client) => {
    const { rowCount } = await client.query(
      "UPDATE users SET password_hash = $2 WHERE id = $1 AND role = 'eleve'",
      [userId, digest]
    );
    return (rowCount ?? 0) > 0;
  });
}

/** Archive ou réactive un élève. Renvoie false si l'id n'est pas un élève. */
export async function setArchived(userId: string, archived: boolean): Promise<boolean> {
  return withClient(async (client) => {
    const { rowCount } = await client.query(
      'UPDATE users SET archived_at = CASE WHEN $2 THEN now() ELSE NULL END '
        + "WHERE id = $1 AND role = 'eleve'",
      [userId, archived]
    );
    return (rowCount ?? 0) > 0;
  });
}

/** Indique si le compte est archivé (false si l'id est inconnu). */
export async function isArchived(userId: string): Promise<boolean> {
  return withClient(async (client) => {
    const { rows } = await client.query<{ archived_at: Date | null }>(
      'SELECT archived_at FROM users WHERE id = $1',
      [userId]
    );
    return rows[0]?.archived_at != null;
  });
}