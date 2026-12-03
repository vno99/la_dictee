# Gestion des comptes élèves — conception

**Date :** 2026-12-03
**Statut :** validé

## Intent

Le seed crée un compte parent et un compte élève. Un foyer avec plusieurs enfants doit
pouvoir gérer ces comptes depuis l'application, sans accès direct à la base. Le parent
crée un élève, réinitialise son mot de passe, puis archive ou réactive son accès.

## Buts

- Donner au parent un écran `/parent/users` pour gérer les comptes élèves.
- Créer, réinitialiser, archiver et désarchiver un élève.
- Refuser la connexion d'un compte archivé.
- Conserver l'historique scolaire d'un élève archivé.

## Non-buts

- Pas de gestion des comptes parent : ils restent ceux du seed (un seul foyer).
- Pas d'auto-inscription ni de création par l'élève.
- Pas de réinitialisation par e-mail (tout est auto-hébergé).
- Pas de suppression définitive de compte.
- L'élève ne gère aucun compte.

## Contraintes

- Stack imposée : Next.js 16 (App Router), PostgreSQL 16, Docker.
- Authentification par cookie JWT, mots de passe hachés en bcrypt.
- `requireRole('parent')` protège tout `/parent/*`.
- Aucune donnée ne sort de la machine.

## Approches

1. **Création seule** — le parent ajoute un élève, sans suppression ni réinitialisation.
   *Écartée* : un outil qui vit plusieurs années doit pouvoir retirer un accès ou
   réinitialiser un mot de passe sans passer par la base.
2. **Gestion complète + suppression définitive** — création, reset, suppression avec
   cascade sur les données. *Écartée* : la perte de l'historique scolaire est
   dommageable, et un compte supprimé ne se réactive pas.
3. **Gestion complète + archivage** — création, reset, archivage et réactivation.
   *Retenue* : robuste dans la durée, réversible, conserve l'historique.

## Conception

### Modèle de données

```sql
ALTER TABLE users ADD COLUMN archived_at timestamptz NULL;
```

`username` reste `UNIQUE`. Un compte archivé conserve ses lignes liées.

### Authentification

`authenticate()` (dans `apps/web/lib/login.ts`) ajoute `AND archived_at IS NULL` à la
requête. Un compte archivé reçoit donc le message générique « identifiants invalides »,
sans indiquer que le compte existe.

### Routes

Toutes exigent `requireRole('parent')` :

| Route | Effet |
|---|---|
| `GET /parent/users` | Liste des élèves, archivés inclus avec un marqueur |
| `POST /parent/users` | Création (username, mot de passe) |
| `POST /parent/users/[id]/password` | Réinitialisation (nouveau mot de passe) |
| `POST /parent/users/[id]/archive` | Archivage (`archived_at = now()`) |
| `POST /parent/users/[id]/restore` | Désarchivage (`archived_at = NULL`) |

### Interface

Un tableau : identifiant, rôle, état (actif / archivé), actions. Les formulaires de
création et de réinitialisation demandent un mot de passe, jamais affiché ensuite.

### Sécurité

- Mots de passe hachés par `hashPassword()` (bcrypt, coût 10).
- Aucun hash ni mot de passe renvoyé au client.
- Messages d'erreur génériques.
- Un parent ne peut ni s'archiver ni se réinitialiser depuis cet écran.

### Tests

- `vitest` : matcher de routes, `authenticate()` avec compte archivé, logique des routes.
- `pytest` : présence et type de la colonne `archived_at`.

## Reste à trancher

- Format du `username` : non contraint pour l'instant (unicité seule).
- Longueur minimale du mot de passe : non contrainte pour l'instant.