import { getSession } from './guard';
import type { Session } from './session';

/** Session courante si le rôle est parent, sinon null (pour les routes API). */
export async function requireParentApi(): Promise<Session | null> {
  const session = await getSession();
  return session && session.role === 'parent' ? session : null;
}