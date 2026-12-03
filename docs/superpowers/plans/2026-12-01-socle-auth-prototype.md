# Plan 1 — Socle, Auth et prototype de risque (HTR/TTS) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Monter le socle Docker (Next.js + PostgreSQL + service Python GPU), poser une authentification réelle parent/élève, et valider par un prototype jetable que la HTR auto-hébergée est pédagogiquement acceptable (go/no-go).

**Architecture:** Monorepo. `apps/web` (Next.js App Router, TypeScript) sert l'UI et l'API ; `services/db` (PostgreSQL) ; `services/ai` (Python/FastAPI, GPU) héberge les futurs moteurs. Un prototype jetable sous `services/ai/spike/` teste TrOCR/PaddleOCR (HTR) et Piper (TTS) sur une vraie copie fournie par l'utilisateur.

**Tech Stack:** Next.js 16 (App Router) + TypeScript, PostgreSQL 16, Python 3.11 + FastAPI, Docker Compose, Vitest (tests unit), `jose` (JWT), `bcryptjs` (hash).

**Spec:** `docs/superpowers/specs/2026-12-01-dictee-design.md`

## Global Constraints

- Tout **auto-hébergé** : aucune API cloud, aucune donnée ne sort de la machine.
- HTR et TTS tournent **sur GPU** (RTX 3070 8 Go).
- Deux rôles seulement : `parent` et `eleve` (valeurs exactes en base).
- Note sur 20, 1 faute = −1 point (définition complète au Plan 4).
- Stack imposée : Next.js, PostgreSQL, Docker, Python.
- Philosophie « illisible = faute » : le prototype vise « assez bon pour être pédagogique », pas la perfection.

## Review Focus

- **Photo de copie de mauvaise qualité** (floue, penchée, ombre) : un parent s'attend à un verdict de confiance explicite, pas à une reconnaissance silencieusement fausse → testé au Task 4 (le spike rapporte un score de confiance par page).
- **Accès de l'élève à une route parent** : un élève ne doit jamais atteindre l'import/réglages/suivi → testé au Task 3 (`requireRole('parent')` redirige).
- **Mot de passe oublié / hash invalide** : la connexion doit échouer proprement sans révéler quel champ est faux → testé au Task 3.
- **Docker Compose sans GPU disponible** : le service `ai` doit démarrer en mode dégradé (sans CUDA) sans planter tout le stack → testé au Task 1 (healthcheck du service `ai`).
- **Image de copie absente du spike** : le prototype doit échouer avec un message clair listant les fichiers attendus, pas avec une traceback → testé au Task 4.

---

### Task 1: Socle Docker Compose (PostgreSQL + Next.js + service AI)

**Files:**
- Create: `docker-compose.yml`
- Create: `apps/web/package.json`
- Create: `apps/web/Dockerfile`
- Create: `services/ai/Dockerfile`
- Create: `services/ai/requirements.txt`
- Create: `services/ai/app/main.py`
- Test: `services/ai/tests/test_health.py`

**Interfaces:**
- Consumes: rien (premier task).
- Produces: stack joignable — `web` sur `:3300`, `db` sur `:5438`, `ai` sur `:8300` avec `GET /health` renvoyant `{"status":"ok","cuda":bool}`.

- [ ] **Step 1: Écrire le test de santé du service AI (échouant)**

```python
# services/ai/tests/test_health.py
from fastapi.testclient import TestClient
from app.main import app

def test_health_reports_status_and_cuda_flag():
    r = TestClient(app).get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert isinstance(body["cuda"], bool)
```

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `docker compose run --rm ai pytest tests/test_health.py -v`
Expected: FAIL (module `app.main` absent ou route `/health` absente).

- [ ] **Step 3: Implémenter `services/ai/app/main.py`**

`app = FastAPI()` avec `GET /health` renvoyant `{"status": "ok", "cuda": torch.cuda.is_available()}` (importer `torch` dans un `try/except`, `cuda=False` si indisponible — mode dégradé sans GPU).

- [ ] **Step 4: Écrire `docker-compose.yml` et les Dockerfiles**

`db` (postgres:16, volume nommé, healthcheck `pg_isready`, mapping `5438:5432`), `web` (build `apps/web`, `depends_on` db sain, mapping `3300:3000`), `ai` (build `services/ai`, mapping `8300:8000`, `deploy.resources.reservation.devices` pour le GPU mais démarrant sans si absent). `requirements.txt`: `fastapi`, `uvicorn`, `pytest`, `httpx`, `torch`.

- [ ] **Step 5: Vérifier que la stack démarre et que le healthcheck passe**

Run: `docker compose up -d && docker compose exec ai pytest tests/test_health.py -v`
Expected: PASS ; `curl localhost:8300/health` renvoie `{"status":"ok","cuda":true|false}`.

- [ ] **Step 6: Commit**

```bash
git add docker-compose.yml apps/web services/ai
git commit -m "chore: docker compose skeleton with db, web, ai services"
```

### Task 2: Schéma de base et seed des comptes

**Files:**
- Create: `services/db/migrations/001_init.sql`
- Create: `services/db/migrate.mjs`
- Modify: `apps/web/package.json` (script `db:migrate`)
- Test: `services/db/tests/schema.test.mjs`

**Interfaces:**
- Consumes: `db` sain (Task 1).
- Produces: table `users(id uuid pk default gen_random_uuid(), username text unique not null, password_hash text not null, role text not null check (role in ('parent','eleve')), created_at timestamptz default now())` ; seed un `parent` et un `eleve` (mots de passe via variable d'env `SEED_PASSWORD`, hash fourni par le script).

- [ ] **Step 1: Écrire le test de schéma (échouant)**

```js
// services/db/tests/schema.test.mjs
import { test } from 'node:test';
import assert from 'node:assert';
import pg from 'pg';

test('users table exists with role constraint', async () => {
  const c = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await c.connect();
  const cols = await c.query("select column_name from information_schema.columns where table_name='users'");
  assert.deepEqual(cols.rows.map(r => r.column_name).sort(),
    ['created_at','id','password_hash','role','username']);
  await c.end();
});
```

- [ ] **Step 2: Lancer le test, vérifier l'échec**

Run: `node --test services/db/tests/schema.test.mjs`
Expected: FAIL (table `users` absente).

- [ ] **Step 3: Écrire `001_init.sql` et `migrate.mjs`**

`001_init.sql` : la table `users` ci-dessus + index sur `username`. `migrate.mjs` : lit les `.sql` de `migrations/` triés, les applique dans une transaction via `pg`, puis insère le seed si absent (`ON CONFLICT (username) DO NOTHING`).

- [ ] **Step 4: Appliquer la migration et vérifier le test**

Run: `docker compose run --rm -e DATABASE_URL=... web npm run db:migrate && node --test services/db/tests/schema.test.mjs`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add services/db apps/web/package.json
git commit -m "feat: users schema and seed migration"
```

### Task 3: Authentification réelle et garde de rôle

**Files:**
- Create: `apps/web/lib/auth.ts`
- Create: `apps/web/lib/session.ts`
- Create: `apps/web/middleware.ts`
- Create: `apps/web/app/login/page.tsx`
- Create: `apps/web/app/api/login/route.ts`
- Test: `apps/web/lib/auth.test.ts`
- Test: `apps/web/middleware.test.ts`

**Interfaces:**
- Consumes: table `users` (Task 2).
- Produces:
  - `hashPassword(plain: string): Promise<string>` (bcryptjs)
  - `verifyPassword(plain: string, hash: string): Promise<boolean>`
  - `createSession(userId: string, role: 'parent'|'eleve'): Promise<string>` (JWT `jose`, cookie httpOnly)
  - `getSession(): Promise<{ userId: string; role: 'parent'|'eleve' } | null>`
  - `requireRole(role: 'parent'|'eleve'): Promise<Session>` (redirige vers `/login` si absent/mauvais rôle)
  - `POST /api/login` { username, password } → 200 + cookie, 401 sinon (message générique « identifiants invalides »).

- [ ] **Step 1: Écrire les tests unitaires d'auth (échouants)**

```ts
// apps/web/lib/auth.test.ts
import { expect, test } from 'vitest';
import { hashPassword, verifyPassword } from './auth';

test('hash is verifiable and rejects wrong password', async () => {
  const h = await hashPassword('secret123');
  expect(await verifyPassword('secret123', h)).toBe(true);
  expect(await verifyPassword('wrong', h)).toBe(false);
});
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `docker compose run --rm web npx vitest run lib/auth.test.ts`
Expected: FAIL (`hashPassword` non défini).

- [ ] **Step 3: Implémenter `lib/auth.ts` et `lib/session.ts`**

`hashPassword`/`verifyPassword` via `bcryptjs`. `createSession` signe un JWT (claims `sub`, `role`, `exp` 7 j) avec `jose` (clé `SESSION_SECRET`). `getSession` lit le cookie httpOnly et vérifie le JWT. `requireRole` appelle `getSession` puis `redirect('/login')` si rôle inattendu.

- [ ] **Step 4: Écrire et faire passer le test de middleware**

```ts
// apps/web/middleware.test.ts
import { expect, test } from 'vitest';
import { matcherFor } from './middleware';
// Vérifie qu'un chemin /parent/* sans session de rôle parent redirige vers /login.
```

Run: `docker compose run --rm web npx vitest run middleware.test.ts`
Expected: PASS.

- [ ] **Step 5: Écrire l'écran et la route de login, tester le 401 générique**

Run: `docker compose run --rm web npx vitest run`
Expected: PASS (tous verts).

- [ ] **Step 6: Commit**

```bash
git add apps/web/lib apps/web/middleware.ts apps/web/app
git commit -m "feat: credential auth with parent/eleve role guard"
```

### Task 4: Prototype de risque HTR/TTS (go/no-go) — spike jetable

> Spike : pas de TDD strict, pas de code conservé tel quel. Objectif = un verdict écrit. Nécessite une **vraie copie manuscrite** (image) et son **texte de référence** fournis par l'utilisateur, placés dans `services/ai/spike/inputs/` (ignoré par git).

**Files:**
- Create: `services/ai/spike/run_spike.py`
- Create: `services/ai/spike/REPORT.md` (verdict, rempli à la main)
- Create: `services/ai/spike/.gitignore`

**Interfaces:**
- Consumes: service `ai` (Task 1), GPU.
- Produces: `REPORT.md` contenant, par page : le texte reconnu, le texte de référence, un **score de confiance** HTR, et un verdict go/no-go argumenté.

- [ ] **Step 1: Écrire le garde d'entrée (inputs manquants)**

`run_spike.py` : si `inputs/` ne contient pas d'image ou de `.txt` de référence, exit avec message listant les fichiers attendus (pas de traceback).

- [ ] **Step 2: Vérifier le message d'erreur**

Run: `docker compose run --rm ai python spike/run_spike.py`
Expected: message clair « place une image et un .txt de référence dans spike/inputs/ », exit code 2.

- [ ] **Step 3: Brancher la HTR (PaddleOCR ou TrOCR) et la TTS (Piper)**

HTR : charger le modèle, transcrire l'image, calculer un score de confiance moyen. TTS : synthétiser le texte de référence en WAV, vérifier la présence de pauses. Choisir la bibliothèque selon le résultat (noter le choix dans `REPORT.md`).

- [ ] **Step 4: Produire le verdict**

Run: `docker compose run --rm ai python spike/run_spike.py`
Expected: `REPORT.md` rempli. **Critère go :** le texte reconnu est assez fidèle pour que la correction soit pédagogiquement utile (les mots corrects sont reconnus ; les mots illisibles sont clairement absents, pas inventés). Si no-go, **arrêter** et rediscuter avec l'utilisateur avant tout Plan 2+.

- [ ] **Step 5: Commit**

```bash
git add services/ai/spike/run_spike.py services/ai/spike/REPORT.md services/ai/spike/.gitignore
git commit -m "spike: HTR/TTS feasibility verdict (go/no-go)"
```

## Notes pour l'exécution

- Les Plans 2 à 5 (import/extraction, dictée+TTS, correction+notation, suivi) viendront après validation du verdict go.
- `SESSION_SECRET`, `SEED_PASSWORD`, `DATABASE_URL` sont fournis par variables d'environnement (fichier `.env` local, ignoré par git).