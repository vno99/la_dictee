# Conception — Fiabiliser la HTR avant alignement (La Dictée)

Date : 2026-12-02
Statut : brouillon pour relecture
Références : `docs/superpowers/specs/2026-12-01-dictee-design.md` (spec), `docs/superpowers/plans/2026-12-01-socle-auth-prototype.md` (plan 1)

## Intention et raison d'être

Le spike du plan 1 (Task 4) a conclu **NO-GO pour la HTR autonome** : sur la copie de
référence, PaddleOCR (PP-OCRv6) atteint un WER de 66,2 % et TrOCR
(`dj0w/trocr-french-handwriting-v5`) 86,5 %. Une correction construite sur cette
reconnaissance sanctionnerait l'élève sur des mots qu'il a écrits juste.

La spec prévoit une correction par **alignement texte de référence / texte reconnu**
(ligne 75) et laisse explicitement la stratégie fine au constructeur (ligne 136). Ce
document fixe cette stratégie : **fiabiliser la reconnaissance avant d'aligner**.

## Décision structurante

L'erreur la plus grave est de **valider un mot que l'élève a écrit faux**
(décision du 2026-12-02). Toute la conception en découle : un mot n'est validé que
si la reconnaissance est confiante *et* l'alignement non ambigu ; le doute se
compte en faute, conformément à la philosophie « illisible = faute » (spec ligne 36).

## Objectifs

- Abaisser le WER sous **30 %** sur la copie de référence.
- Rendre la confiance **calibrée** : les mots validés sont justes dans **≥ 95 %** des cas.
- Fournir un **instrument de mesure reproductible** (WER + calibration) avant tout
  changement d'architecture.
- Alimenter une **boucle de fine-tuning** sans étiquetage manuel, le texte de
  référence servant d'étiquette.

## Non-objectifs

- Une HTR parfaite ou « assez bonne pour tout ».
- Une correction manuelle par le parent (spec ligne 129 : aucun secours manuel prévu).
- Tout envoi de données à un service tiers (spec ligne 38).
- L'implémentation de l'alignement lui-même : ce document s'arrête à C5, qui ne fait
  que constater que l'entrée est exploitable.
- Toute modification de la spec `2026-12-01` : elle reste la référence.

## Anti-objectifs (échec même si ça « marche »)

- Valider un mot écrit faux.
- Présenter une confiance non calibrée comme fiable.
- Améliorer le WER en dégradant la calibration — par exemple en validant davantage
  sans vérifier que les validations sont justes.
- Sur-ajuster l'outil à l'écriture d'un seul élève au point qu'il devienne faux pour
  un autre.

## Contraintes

- **Tout auto-hébergé**, aucune API cloud (spec ligne 44).
- Matériel : **RTX 3070 8 Go VRAM**, non utilisée à ce jour (le spike tourne en CPU).
- Stack imposée : Next.js, PostgreSQL, Docker, Python (spec ligne 42).
- **Le texte de référence est l'étiquette** : il n'existe pas de vérité terrain
  manuelle au-delà de ce texte.
- Une photo = une dictée en v1 (spec ligne 121).
- Le spike est jetable ; rien de ce qui précède n'est conservé tel quel.

## Approches

### A. Alignement strict immédiat

Douter = faute, dès maintenant, sur la sortie HTR actuelle.

*Trade-off* : honnête mais inutilisable — sur la copie de référence, la note
s'effondre à 0/20 et la liste des mots à retravailler couvre toute la copie.
Aucune marge d'amélioration ensuite.

### B. Deux niveaux de faute

Distinguer « faute sûre » (comparaison nette) et « illisible » (doute), les deux
comptées, affichées différemment.

*Trade-off* : plus honnête à l'écran, mais la note reste la même. Ne traite pas la
cause du problème, qui est en amont.

### C. Fiabiliser la reconnaissance, puis aligner — **retenu**

Réduire le bruit et rendre la confiance exploitable avant d'aligner.

*Trade-off* : plus long, suppose de disposer du GPU et d'une boucle
d'entraînement ; en échange, c'est la seule piste qui mène à un outil utilisable.

## Ce qui est décidé

### C1 — Instrument de mesure

Un script d'évaluation qui, sur une copie et son texte de référence, exécute les
moteurs disponibles et rapporte WER et courbe de calibration. Cet instrument
précède tout changement : sans lui, les modifications se font au jugement.

### C2 — Prétraitement et segmentation

Redressement de la page (UVDoc est déjà présent), binarisation, retrait des lignes.
La segmentation actuelle par boîtes PaddleOCR fusionne des colonnes — un défaut
visible dans la sortie TrOCR du spike. Corriger les crops est le gain le plus
immédiat, indépendant du modèle.

### C3 — GPU et modèle plus gros

Passer en CUDA (`torch` build cu121, `paddlepaddle-gpu`) afin d'exploiter la RTX
3070 Ti et de raccourcir les boucles d'itération.

**PaddleOCR est le moteur retenu** : il devance TrOCR de 20 points de WER (66,2 %
contre 86,5 %) et sa confiance est exploitée (0,783 contre 0,130). `trocr-large-handwritten-fr`
n'est envisagé qu'en secours, si PaddleOCR plafonne après C2 — pari non justifié en
l'état.

### C4 — Boucle de fine-tuning

Le texte de référence fournit l'étiquette : chaque dictée corrigée produit un
couple (image, texte attendu) réutilisable pour un fine-tuning (LoRA ou
équivalent). Plus l'élève écrit, mieux l'outil le lit.

### C5 — Alignement strict

À réaliser seulement après C1–C4. Le critère d'entrée est le gate ci-dessous.

### Gate de sortie

> **WER normalisé < 30 %** (casse, accents et ponctuation retirés) **et** sur un
> échantillon d'au moins **20 mots validés** vérifiés à la main, **zéro fausse
> validation**.

La calibration ne peut pas se mesurer contre le seul texte de référence : si
l'élève écrit `cat` et que la HTR lit `chat`, la référence dit `chat` et la
comparaison conclut « validé » — une fausse validation qu'aucune mesure fondée sur
la référence ne peut détecter. La vérification par échantillon (deux minutes de
relecture) est donc le seul moyen falsifiable de mesurer le risque.

Le WER est mesuré en version normalisée : un WER brut, accents et ponctuation
inclus, resterait structurellement au-dessus de 30 % même avec une HTR correcte.
Le taux d'erreur d'accent est mesuré séparément, la spec comptant l'accent comme
faute distincte (ligne 111).

Si le gate n'est pas atteint, le travail s'arrête et la question est rediscutée avec
l'utilisateur, dans le même esprit que le go/no-go du plan 1.

## Décisions du 2026-12-02

- **Périmètre initial** : la copie transmise (`services/ai/spike/inputs/copie.jpeg`)
  et son texte de référence. Pas de transcription manuelle dans l'immédiat.
- **Volume de copies** : des copies supplémentaires peuvent être produites à la
  demande ; C1 et C2 se font sur la copie unique, C4 attend un corpus plus large.
- **Gate** : version à échantillon ci-dessus, la version « ≥ 95 % » étant
  infalsifiable sans transcription manuelle.
- **GPU** : la machine porte une RTX 3070 Ti Laptop 8 Go (pilote 621.40) et Docker
  29.9.2. **Vérifié le 2026-12-02** : `docker run --rm --gpus all` expose bien le GPU
  au conteneur (`nvidia-smi` renvoie la 3070 Ti, 8192 Mo). C3 peut donc viser les
  conteneurs ; ce n'est pas un chantier d'infrastructure.
- **Élève** : un seul en v1, modèle partagé ; un adaptateur par élève n'est
  envisagé que si un second élève apparaît.
- **Latence de correction non contrainte** : l'élève n'a pas besoin de sa note
  immédiatement, une correction peut prendre jusqu'à une semaine (décision du
  2026-12-02). Le temps de traitement par page n'est pas un critère
  d'architecture.
- **Mapping ligne ↔ référence** : inclus dans C2 comme sous-étape mesurée, C4 en
  dépendant.

## Laissé au constructeur

- Le choix exact des bibliothèques et des versions (PaddleOCR vs TrOCR, modèle
  `base` vs `large`).
- Le seuil de confiance exact et la méthode de calibration (température,
  régression, seuil par longueur de mot).
- L'architecture de la boucle de fine-tuning (périmètre, fréquence, rétention des
  couples image/texte).
- Le stockage et la rétention des images de copie (spec ligne 122 : conservées
  localement).
- La présentation de l'instrument de mesure (sortie console, fichier, rapport).

## Risques

- **Le gate peut ne pas être atteint.** C est un pari, pas une garantie ; le coût
  doit rester proportionné au fait que le plan 1 a déjà dit non une fois.
- **Démarrage à froid du fine-tuning** : les premières dictées ne produisent pas
  de données exploitables avant un certain volume.
- **Dérive de calibration** : un modèle qui se réentraîne peut devenir
  sur-confiant ; la calibration doit être remesurée à chaque itération.
- **Effort disproportionné** pour un outil familial à quelques utilisateurs.