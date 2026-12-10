-- Pega esto en BigQuery Studio (proyecto bmv-noticias), ejecútalo y baja el resultado como CSV.
-- v2: nombres SIN acentos (GDELT los guarda sin acentos) y sin filtro de dominio .mx. ~310 GB (28% del 1 TiB gratis). 2015-03-01 a 2024-12-31 (sin caja ciega).
WITH base AS (
  SELECT
    TIMESTAMP(PARSE_DATETIME('%Y%m%d%H%M%S', CAST(`DATE` AS STRING))) AS ts,
    REGEXP_REPLACE(NORMALIZE(LOWER(V2Organizations), NFD), r'\pM', '') AS orgs,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone,
    LOWER(SourceCommonName) AS src,
    ENDS_WITH(LOWER(SourceCommonName), '.mx') AS ends_with_mx
  FROM `gdelt-bq.gdeltv2.gkg_partitioned`
  WHERE _PARTITIONTIME >= TIMESTAMP('2015-03-01') AND _PARTITIONTIME < TIMESTAMP_ADD(TIMESTAMP('2025-01-01'), INTERVAL 1 DAY)
    AND `DATE` >= 20150301000000 AND `DATE` < 20250101000000
), tagged AS (
  SELECT ts, tone, ticker FROM base,
    UNNEST([
      IF(REGEXP_CONTAINS(orgs, r'\b(wal\-mart de mexico|walmart de mexico|walmart mexico|walmex)\b'), 'WALMEX.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banorte|grupo financiero banorte)\b'), 'GFNORTEO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo mexico)\b'), 'GMEXICOB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(femsa)\b'), 'FEMSAUBD.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(cemex)\b'), 'CEMEXCPO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del pacifico)\b'), 'GAPB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del sureste)\b'), 'ASURB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del centro norte)\b'), 'OMAB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(bimbo|grupo bimbo)\b'), 'BIMBOA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(gruma)\b'), 'GRUMAB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(kimberly\-clark de mexico)\b'), 'KIMBERA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(coca\-cola femsa)\b'), 'KOFUBL.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(arca continental)\b'), 'AC.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo alfa)\b'), 'ALFAA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(alsea)\b'), 'ALSEA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banbajio)\b'), 'BBAJIOO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(bolsa mexicana de valores)\b'), 'BOLSAA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(becle|jose cuervo)\b'), 'CUERVO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo elektra)\b'), 'ELEKTRA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo carso)\b'), 'GCARSOA1.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo financiero inbursa)\b'), 'GFINBURO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(genomma lab)\b'), 'LABB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(el puerto de liverpool)\b'), 'LIVEPOLC-1.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(megacable)\b'), 'MEGACPO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(orbia)\b'), 'ORBIA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(penoles)\b'), 'PE&OLES.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(promotora y operadora de infraestructura)\b'), 'PINFRA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(qualitas)\b'), 'Q.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banregio)\b'), 'RA.MX', NULL)
    ]) AS ticker
  WHERE ticker IS NOT NULL AND tone IS NOT NULL AND (TRUE)
), loc_t AS (
  SELECT ticker, tone, DATETIME(ts, 'America/Mexico_City') AS lt FROM tagged
)
SELECT
  IF(EXTRACT(HOUR FROM lt) >= 15, DATE_ADD(DATE(lt), INTERVAL 1 DAY), DATE(lt)) AS sesion,
  ticker, AVG(tone) AS tono, COUNT(*) AS n
FROM loc_t GROUP BY sesion, ticker ORDER BY sesion, ticker
