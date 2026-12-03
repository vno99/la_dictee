export type NewUserInput =
  | { ok: true; username: string; password: string }
  | { ok: false; error: string };

/** Valide le corps d'une création d'élève. */
export function parseNewUser(body: unknown): NewUserInput {
  if (typeof body !== 'object' || body === null) {
    return { ok: false, error: 'champs requis' };
  }
  const { username, password } = body as Record<string, unknown>;
  if (
    typeof username !== 'string'
    || username.trim() === ''
    || typeof password !== 'string'
    || password === ''
  ) {
    return { ok: false, error: 'champs requis' };
  }
  return { ok: true, username, password };
}