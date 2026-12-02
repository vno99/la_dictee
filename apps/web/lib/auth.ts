import bcrypt from 'bcryptjs';

/** Hash un mot de passe en clair (bcrypt, coût 10). */
export async function hashPassword(plain: string): Promise<string> {
  return bcrypt.hash(plain, 10);
}

/** Vérifie un mot de passe en clair contre un hash bcrypt. */
export async function verifyPassword(plain: string, hash: string): Promise<boolean> {
  return bcrypt.compare(plain, hash);
}