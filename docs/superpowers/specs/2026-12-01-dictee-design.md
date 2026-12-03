# Conception — Application de dictées (La Dictée)

Date : 2026-12-01
Statut : brouillon pour relecture

## Intention et raison d'être

Un outil **familial** pour entraîner un élève (3e) à la dictée manuscrite. Objectif
pédagogique : qu'il écrive à la main en faisant de moins en moins de fautes, avec un
suivi de progression dans le temps.

L'outil ne **compose jamais** de texte. Il prélève un extrait d'un document existant
et le soumet tel quel à l'élève.

## Objectifs

- Générer une dictée en extrayant ~N mots d'un document numérique importé.
- Lire la dictée à voix haute (TTS), d'un seul tenant, avec pauses et ponctuation,
  à un débit réglé en amont.
- Recevoir la copie manuscrite (photo ou scan), la reconnaître (HTR) et afficher une
  correction : texte original en regard de la copie, fautes surlignées et catégorisées.
- Suivre la progression : historique des dictées, scores, points récurrents, mots à
  retravailler.
- Permettre de refaire une dictée (optionnel, suggéré si le score est faible).

## Non-objectifs

- Pas de génération/composition de texte par IA.
- Pas de correction « notée » officielle : l'outil est un entraînement, pas une évaluation.
- Pas de multi-établissement / multi-classe : un seul foyer, quelques utilisateurs.
- Pas d'application mobile native : interface web responsive (le téléphone sert à photographier).

## Anti-objectifs (ce qui serait un échec même si ça « marche »)

- Une correction fausse ou floue présentée comme fiable : elle ferait apprendre de
  mauvaises formes. La philosophie retenue est **« illisible = faute »**, comme un
  professeur — un meilleur effort honnête vaut mieux qu'une fausse précision.
- Envoyer l'écriture d'un mineur à un service tiers (rejeté : tout est auto-hébergé).

## Contraintes

- Stack imposée : **Next.js** (front), **PostgreSQL** (base), **Docker**, **Python**
  (services d'IA).
- **Tout auto-hébergé**, aucune API cloud pour les données sensibles.
- Matériel : machine de la maison avec **RTX 3070 8 Go VRAM** → HTR et TTS sur GPU.
- Textes sources **numériques** (texte sélectionnable), pas de PDF scannés en image.
- Utilisateurs : **parent** (administrateur) et **élève** uniquement.
- **Authentification réelle** : chaque utilisateur a un identifiant + mot de passe, sessions
  classiques. L'espace parent (import, réglages, suivi) est protégé et inaccessible à l'élève.

## Approches

Le choix structurant était l'emplacement des moteurs d'IA (voix + lecture d'écriture).

1. **Tout auto-hébergé (open source dans Docker)** — *retenu.* TTS via Piper/Coqui,
   HTR via TrOCR ou PaddleOCR sur GPU. Privé, gratuit, hors-ligne, cohérent avec la
   stack Python. Point faible (précision HTR sur écriture brouillonne) assumé via
   « illisible = faute ».
2. APIs cloud (Azure/Google) — meilleure précision, mais envoi des données d'un mineur
   à un tiers, coût par page, dépendance internet. Écartée.
3. Hybride (auto-hébergé + secours cloud) — écartée : complexité inutile pour un outil
   familial, et contredit l'exigence de confidentialité.

## Architecture (vue d'ensemble)

- **Front** Next.js : écrans parent (import, réglages, suivi, comptes) et élève
  (dictée, correction).
- **API / orchestration** : couche applicative (Next.js server routes ou service Python
  dédié) qui pilote les services d'IA et la base.
- **Services Python (GPU)** :
  - *Extraction* : parsing des documents (PDF/DOCX/TXT/EPUB) → texte structuré (paragraphes/phrases).
  - *Sélection* : prélèvement d'un bloc d'environ N mots, borné par paragraphe/début et
    phrase/paragraphe/fin.
  - *TTS* : synthèse vocale française avec pauses/ponctuation, débit paramétrable.
  - *HTR* : reconnaissance de l'écriture manuscrite sur l'image de la copie.
  - *Correction* : alignement texte de référence / texte reconnu, catégorisation des fautes.
- **PostgreSQL** : documents, extraits, dictées, tentatives, résultats, utilisateurs.
- **Docker Compose** : assemblage de tous les services sur la machine du foyer.

## Modèle de données (entités principales)

- `user` (rôle : parent | élève).
- `document` (titre, format d'origine, texte extrait structuré).
- `dictation` (référence à un extrait, nombre de mots, débit, date « du jour », marqueur
  d'extrait déjà utilisé pour éviter la réutilisation).
- `attempt` (dictée + élève, image de copie, texte reconnu, score, statut).
- `error` (attempt, type {orthographe, grammaire, accent, illisible}, mot/segment,
  correction attendue).
- `practice_word` (mot récurrent à retravailler, agrégé par élève).

## Flux fonctionnels

1. **Import (parent)** : upload d'un document → extraction → stockage du texte structuré.
2. **Création de dictée** : trois cas, par priorité —
   (a) le parent a **préparé un texte** à l'avance (document + N mots + débit) ;
   (b) le parent **suggère de refaire** une dictée déjà faite ;
   (c) sinon, quand l'élève se connecte, la dictée du jour est « générée » automatiquement :
   le système choisit un bloc d'environ N mots (début de paragraphe → fin de phrase/paragraphe)
   dans un document, en **évitant les passages déjà utilisés** (registre des passages).
   Dans tous les cas, aucun texte n'est composé.
3. **Dictée (élève)** : écran sans texte, lecture TTS d'un tenant, écriture manuscrite.
4. **Correction** : upload photo/scan → HTR → écran « original | copie » avec fautes
   surlignées et catégorisées ; illisible = faute.
5. **Suivi** : historique, notes /20, points récurrents et **liste de mots à retravailler
   purement consultative** (aucune réinjection dans les dictées — il n'y a pas de génération).
   Si le score est faible (< 10/20), l'élève est **invité à refaire** la dictée ; les
   tentatives multiples sont conservées.

## Notation

- Chaque faute = **1 point en moins**, note **sur 20** (plancher à 0).
- Types de faute : orthographe, grammaire, accent, illisible. Une faute d'accent compte
  pour **une seule** faute (catégorie « accent », pas de double comptage).
- Un passage illisible est compté **un mot faux par mot manquant**.
- **Score acceptable = 10/20** ; en dessous, dictée « faible » → invitation à refaire.

## Conservation

- **Pas d'application mobile** : l'élève se connecte via l'URL de l'appli dans un navigateur
  (PC ou smartphone). Sur smartphone, l'upload de la copie se fait directement en **prenant
  la photo depuis le navigateur**.
- Une photo = une dictée (N mots tiennent sur une page) en v1.
- Les images de copie sont **conservées localement** (nécessaire pour revoir et refaire).

## Risques et validation

- **Risque principal : qualité de la HTR** sur l'écriture réelle de l'élève. À valider par
  un **prototype sur une vraie copie** avant de construire l'ensemble. Le prototype est un
  **vrai go/no-go** : seuil d'acceptation = « assez bon pour être pédagogique », pas « parfait ».
  **Aucun secours manuel** n'est prévu (pas de correction parent) : si la HTR n'atteint pas le
  seuil, le système n'a pas de valeur et la question devra être rediscutée.

## Laissé au constructeur

- Choix précis des bibliothèques (Piper vs Coqui, TrOCR vs PaddleOCR) selon résultats du prototype.
- Détails d'UI, formulation des écrans, identité visuelle.
- Stratégie fine d'alignement pour la catégorisation des fautes.