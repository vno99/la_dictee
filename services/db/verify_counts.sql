-- verify_counts.sql — affiche le nombre de lignes de chaque table utilisateur.
-- Dynamique : parcourt pg_tables, aucune liste de tables à maintenir.
SELECT
  schemaname  AS "schema",
  relname     AS "table",
  n_live_tup  AS "rows"
FROM pg_stat_user_tables
ORDER BY schemaname, relname;