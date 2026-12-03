import { SignJWT, jwtVerify } from 'jose';

export type Role = 'parent' | 'eleve';
export type Session = { userId: string; role: Role };

const COOKIE_NAME = 'session';
const MAX_AGE_SECONDS = 60 * 60 * 24 * 7; // 7 jours

function secretKey(): Uint8Array {
  const secret = process.env.SESSION_SECRET ?? 'dev-secret-change-me';
  return new TextEncoder().encode(secret);
}

/** Crée un JWT de session signé (claims: sub=userId, role). */
export async function createSession(userId: string, role: Role): Promise<string> {
  return new SignJWT({ role })
    .setProtectedHeader({ alg: 'HS256' })
    .setSubject(userId)
    .setIssuedAt()
    .setExpirationTime(`${MAX_AGE_SECONDS}s`)
    .sign(secretKey());
}

/** Vérifie un JWT et renvoie la session, ou null s'il est invalide. */
export async function verifyToken(token: string): Promise<Session | null> {
  try {
    const { payload } = await jwtVerify(token, secretKey());
    const role = payload.role;
    if (!payload.sub || (role !== 'parent' && role !== 'eleve')) return null;
    return { userId: payload.sub, role };
  } catch {
    return null;
  }
}

export { COOKIE_NAME, MAX_AGE_SECONDS };