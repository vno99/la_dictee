import type { Role } from './session';

/**
 * Mappe un chemin vers le rôle requis pour y accéder, ou null s'il est public.
 * Fonction pure (sans dépendance au runtime Next) pour être testable isolément.
 */
export function matcherFor(pathname: string): Role | null {
  if (pathname === '/parent' || pathname.startsWith('/parent/')) return 'parent';
  if (pathname === '/eleve' || pathname.startsWith('/eleve/')) return 'eleve';
  return null;
}