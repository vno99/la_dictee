# Gestion des comptes élèves — plan d'exécution

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Permettre à un parent de créer, réinitialiser, archiver et réactiver les comptes élèves depuis `/parent/users`, sans accès direct à la base.

**Architecture:** Une couche d'accès `apps/web/lib/users.ts` (pilote `pg`, comme `login.ts`) porte la logique. Des routes `app/api/users/**` l'exposent, protégées par une session parent. Une page serveur `app/parent/users/page.tsx` liste les élèves et rend un composant client pour les formulaires.

**Tech Stack:** Next.js 16 (App Router), TypeScript, PostgreSQL 16, `pg`, `bcryptjs`, Vitest, pytest.

**Spec:** `docs/superpowers/specs/2026-12-03-gestion-comptes-design.md`

## Global Constraints

- Stack imposée : Next.js 16, PostgreSQL 16, Docker ; aucune donnée ne sort de la machine.
- Mots de passe hachés par `hashPassword()` (bcrypt, coût 10) ; aucun hash renvoyé au client.
- Messages d'erreur génériques ; un compte archivé ne révèle pas son existence.
- Tout `/parent/*` est protégé par `requireRole('parent')` ; les routes `/api/users/**` vérifient la session parent et renvoient 401 sinon.
- `DATABASE_URL` vient de `.env` ; les tests web et db exigent une base migrée.
- Répondre et commenter en français.

## Review Focus

- Un compte archivé tente de se connecter → 401 générique, sans indiquer que le compte existe. *Test : Task 2.*
- Deux élèves avec le même `username` → 409, sans fuite d'information. *Test : Task 4.*
- Un élève appelle `/api/users` → 401. *Test : Task 4.*
- `username` ou `password` vide → 400. *Test : Task 4.*
- Identifiant inconnu sur reset/archive/restore → 404. *Test : Task 5.*
- Un parent tente de s'archiver ou de se réinitialiser → 404 (id non géré). *Test : Task 3.*
- Un élève archivé reste visible dans la liste avec son état. *Test : Task 6.*

---

### Task 1: Colonne `archived_at`

**Files:**
- Create: `services/db/migrations/002_archived_at.sql`
- Modify: `services/db/tests/test_schema.py`

**Interfaces:**
- Consumes: table `users` (migration 001).
- Produces: colonne `users.archived_at timestamptz NULL`.

- [ ] **Step 1: Écrire le test échouant**

Dans `services/db/tests/test_schema.py`, ajouter :

```python
def test_users_has_archived_at():
    with psycopg.connect(DSN) as conn:
        col = conn.execute(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = 'users' AND column_name = 'archived_at'"
        ).fetchone()
        assert col == ("timestamp with time zone",)
```

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `make test-db PYTHON=.venv-db/Scripts/python.exe`
Expected: FAIL (`archived_at` absent).

- [ ] **Step 3: Créer `services/db/migrations/002_archived_at.sql`**

```sql
-- 002_archived_at: archivage réversible des comptes élèves.
ALTER TABLE users ADD COLUMN IF NOT EXISTS archived_at timestamptz NULL;
```

- [ ] **Step 4: Appliquer et relancer le test**

Run: `make migrate PYTHON=.venv-db/Scripts/python.exe && make test-db PYTHON=.venv-db/Scripts/python.exe`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add services/db/migrations/002_archived_at.sql services/db/tests/test_schema.py
git commit -m "feat: archived_at column for reversible account archiving"
```

---

### Task 2: Connexion refusée pour un compte archivé

**Files:**
- Modify: `apps/web/lib/login.ts`
- Test: `apps/web/lib/login.test.ts`

**Interfaces:**
- Consumes: `users.archived_at` (Task 1), `verifyPassword()` de `lib/auth.ts`.
- Produces: `authenticate(username: string, password: string): Promise<Session | null>` — signature inchangée.

- [ ] **Step 1: Écrire le test échouant**

Dans `apps/web/lib/login.test.ts`, ajouter un test qui insère un élève archivé (mot de passe `changeme`, `archived_at = now()`), appelle `authenticate`, attend `null`, puis supprime la ligne en `finally`.

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `cd apps/web && DATABASE_URL="postgresql://dictee:dictee@localhost:5438/dictee" npx vitest run lib/login.test.ts`
Expected: FAIL (le compte archivé est authentifié).

- [ ] **Step 3: Modifier la requête dans `authenticate()`**

Ajouter `AND archived_at IS NULL` au `SELECT ... FROM users WHERE username = $1`.

- [ ] **Step 4: Relancer le test**

Run: idem Step 2.
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/lib/login.ts apps/web/lib/login.test.ts
git commit -m "fix: archived accounts cannot log in"
```

---

### Task 3: Couche d'accès `lib/users.ts`

**Files:**
- Create: `apps/web/lib/users.ts`
- Test: `apps/web/lib/users.test.ts`

**Interfaces:**
- Consumes: `Role` de `lib/session.ts`, `hashPassword()` de `lib/auth.ts`, `DATABASE_URL`.
- Produces:
  - `type ManagedUser = { id: string; username: string; role: Role; archivedAt: Date | null }`
  - `listUsers(): Promise<ManagedUser[]>` — élèves uniquement, archivés inclus.
  - `createUser(username: string, password: string): Promise<ManagedUser>` — rôle `eleve`.
  - `setPassword(userId: string, password: string): Promise<boolean>` — `false` si id inconnu.
  - `setArchived(userId: string, archived: boolean): Promise<boolean>` — `false` si id inconnu.

- [ ] **Step 1: Écrire les tests échouants**

Dans `apps/web/lib/users.test.ts` : créer un élève, le lister, changer son mot de passe puis vérifier la connexion, l'archiver puis vérifier que `authenticate` renvoie `null`, le restaurer, vérifier que `setPassword` et `setArchived` renvoient `false` pour un compte parent, enfin supprimer la ligne en `finally`.

- [ ] **Step 2: Lancer les tests, vérifier l'échec**

Run: `cd apps/web && DATABASE_URL="postgresql://dictee:dictee@localhost:5438/dictee" npx vitest run lib/users.test.ts`
Expected: FAIL (module absent).

- [ ] **Step 3: Implémenter `apps/web/lib/users.ts`**

Une fonction par signature ci-dessus, chacune ouvrant un `pg.Client` comme `login.ts`. `createUser` utilise `INSERT ... RETURNING id, username, role, archived_at` et laisse l'unicité remonter une erreur. `setPassword` et `setArchived` font `UPDATE ... WHERE id = $1 AND role = 'eleve' RETURNING id` et renvoient `false` si aucune ligne (id inconnu ou compte parent).

- [ ] **Step 4: Relancer les tests**

Run: idem Step 2.
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/lib/users.ts apps/web/lib/users.test.ts
git commit -m "feat: data access layer for pupil accounts"
```

---

### Task 4: Validation des entrées et routes liste/création

**Files:**
- Create: `apps/web/lib/user-input.ts`
- Create: `apps/web/lib/api-auth.ts`
- Create: `apps/web/app/api/users/route.ts`
- Test: `apps/web/lib/user-input.test.ts`
- Test: `apps/web/lib/api-auth.test.ts`

**Interfaces:**
- Consumes: `getSession()` de `lib/guard.ts`, `listUsers()` et `createUser()` de `lib/users.ts`.
- Produces:
  - `parseNewUser(body: unknown): { ok: true; username: string; password: string } | { ok: false; error: string }`
  - `requireParentApi(): Promise<Session | null>`
  - `GET /api/users` → 200 `ManagedUser[]`, 401 sinon.
  - `POST /api/users` → 201 `ManagedUser`, 400 si champs invalides, 409 si doublon, 401 sinon.

- [ ] **Step 1: Écrire les tests échouants**

`user-input.test.ts` : `parseNewUser` accepte un couple valide, refuse un `username` vide, refuse un `password` vide, refuse un corps non-objet.
`api-auth.test.ts` : `requireParentApi` renvoie `null` sans session, la session si rôle `parent`, `null` si rôle `eleve`.

- [ ] **Step 2: Lancer les tests, vérifier l'échec**

Run: `cd apps/web && npx vitest run lib/user-input.test.ts lib/api-auth.test.ts`
Expected: FAIL (modules absents).

- [ ] **Step 3: Implémenter `user-input.ts` et `api-auth.ts`**

`parseNewUser` renvoie `{ ok: false, error: 'champs requis' }` si `username` ou `password` est absent, vide ou non textuel. `requireParentApi` appelle `getSession()` et renvoie la session si `role === 'parent'`, `null` sinon.

- [ ] **Step 4: Implémenter `app/api/users/route.ts`**

`GET` : 401 si `requireParentApi()` est `null`, sinon 200 avec `listUsers()`.
`POST` : 401, puis 400 si `parseNewUser` échoue, puis `createUser` ; une violation d'unicité (`code === '23505'`) donne 409 `{ error: 'identifiant déjà utilisé' }`.

- [ ] **Step 5: Relancer les tests et vérifier les types**

Run: `cd apps/web && npx vitest run lib/user-input.test.ts lib/api-auth.test.ts && npx tsc --noEmit`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add apps/web/lib/user-input.ts apps/web/lib/api-auth.ts apps/web/app/api/users/route.ts apps/web/lib/user-input.test.ts apps/web/lib/api-auth.test.ts
git commit -m "feat: list and create pupil accounts API"
```

---

### Task 5: Routes réinitialisation, archivage, restauration

**Files:**
- Create: `apps/web/app/api/users/[id]/password/route.ts`
- Create: `apps/web/app/api/users/[id]/archive/route.ts`
- Create: `apps/web/app/api/users/[id]/restore/route.ts`
- Test: `apps/web/lib/user-input.test.ts` (ajout)

**Interfaces:**
- Consumes: `requireParentApi()`, `parseNewUser` (pour `parsePassword`), `setPassword`, `setArchived` de `lib/users.ts`.
- Produces:
  - `parsePassword(body: unknown): { ok: true; password: string } | { ok: false; error: string }`
  - `POST /api/users/[id]/password` → 204, 400, 404, 401.
  - `POST /api/users/[id]/archive` → 204, 404, 401.
  - `POST /api/users/[id]/restore` → 204, 404, 401.

- [ ] **Step 1: Écrire le test échouant**

Dans `user-input.test.ts`, ajouter : `parsePassword` accepte une chaîne non vide, refuse une chaîne vide ou absente.

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `cd apps/web && npx vitest run lib/user-input.test.ts`
Expected: FAIL (`parsePassword` absent).

- [ ] **Step 3: Implémenter `parsePassword` puis les trois routes**

`parsePassword` : même logique que `parseNewUser` pour le seul `password`.
Chaque route : 401 si `requireParentApi()` est `null` ; lit `id` via `params: Promise<{ id: string }>` ; 400 si le corps est invalide (password) ; 404 si la fonction de `lib/users.ts` renvoie `false` ; 204 sinon.

- [ ] **Step 4: Relancer le test et vérifier les types**

Run: `cd apps/web && npx vitest run lib/user-input.test.ts && npx tsc --noEmit`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/lib/user-input.ts apps/web/lib/user-input.test.ts "apps/web/app/api/users/[id]"
git commit -m "feat: reset, archive and restore pupil accounts API"
```

---

### Task 6: Écran `/parent/users`

**Files:**
- Create: `apps/web/lib/user-state.ts`
- Create: `apps/web/app/parent/users/page.tsx`
- Create: `apps/web/app/parent/users/users-table.tsx`
- Test: `apps/web/lib/user-state.test.ts`

**Interfaces:**
- Consumes: `requireRole('parent')` de `lib/guard.ts`, `listUsers()` de `lib/users.ts`, routes de Tasks 4-5.
- Produces:
  - `userStateLabel(archivedAt: Date | null): 'actif' | 'archivé'`
  - Page `GET /parent/users` (serveur) : liste les élèves.
  - Composant client `UsersTable` : tableau + formulaires d'actions.

- [ ] **Step 1: Écrire le test échouant**

`user-state.test.ts` : `userStateLabel(null)` vaut `'actif'`, `userStateLabel(new Date())` vaut `'archivé'`.

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `cd apps/web && npx vitest run lib/user-state.test.ts`
Expected: FAIL (module absent).

- [ ] **Step 3: Implémenter `user-state.ts` puis la page et le tableau**

`page.tsx` : `const session = await requireRole('parent')` (garde-fou), `const users = await listUsers()`, rend `<UsersTable users={users} />`.
`users-table.tsx` : composant client, tableau (identifiant, état, actions), formulaires `fetch` vers `/api/users`, `/api/users/[id]/password`, `/archive`, `/restore`, puis `router.refresh()`.

- [ ] **Step 4: Relancer le test et vérifier les types**

Run: `cd apps/web && npx vitest run lib/user-state.test.ts && npx tsc --noEmit`
Expected: PASS.

- [ ] **Step 5: Vérification manuelle**

Run: `make up` puis ouvrir `http://localhost:3300/parent/users` avec le compte parent.
Expected: liste des élèves, création, reset, archivage puis restauration fonctionnels ; un élève archivé ne peut plus se connecter.

- [ ] **Step 6: Commit**

```bash
git add apps/web/lib/user-state.ts apps/web/lib/user-state.test.ts apps/web/app/parent/users
git commit -m "feat: parent screen for pupil account management"
```