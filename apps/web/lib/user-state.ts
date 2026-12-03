/** Libellé d'état d'un compte pour l'écran parent. */
export function userStateLabel(archivedAt: Date | null): 'actif' | 'archivé' {
  return archivedAt === null ? 'actif' : 'archivé';
}