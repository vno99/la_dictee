import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';
import { COOKIE_NAME, verifyToken, type Role, type Session } from './session';
import { isArchived } from './users';

/** Lit la session courante depuis le cookie, ou null. */
export async function getSession(): Promise<Session | null> {
  const token = (await cookies()).get(COOKIE_NAME)?.value;
  if (!token) return null;
  const session = await verifyToken(token);
  if (!session) return null;
  // Un compte archivé perd l'accès immédiatement, même avec un cookie valide.
  return (await isArchived(session.userId)) ? null : session;
}

/** Exige un rôle donné ; redirige vers /login sinon. */
export async function requireRole(role: Role): Promise<Session> {
  const session = await getSession();
  if (!session || session.role !== role) redirect('/login');
  return session;
}