-- Pega esto en BigQuery Studio (proyecto bmv-noticias), ejecútalo y baja el resultado como CSV.
-- Procesa ~310 GB (dry run 2026-12-10), ~28% del 1 TiB mensual gratis. Rango 2015-03-01 a 2024-12-31 (la caja ciega 2025+ no se toca).
WITH base AS (
  SELECT
    TIMESTAMP(PARSE_DATETIME('%Y%m%d%H%M%S', CAST(`DATE` AS STRING))) AS ts,
    LOWER(V2Organizations) AS orgs,
    SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone,
    LOWER(SourceCommonName) AS src,
    ENDS_WITH(LOWER(SourceCommonName), '.mx') AS ends_with_mx
  FROM `gdelt-bq.gdeltv2.gkg_partitioned`
  WHERE _PARTITIONTIME >= TIMESTAMP('2015-03-01') AND _PARTITIONTIME < TIMESTAMP_ADD(TIMESTAMP('2025-01-01'), INTERVAL 1 DAY)
    AND `DATE` >= 20150301000000 AND `DATE` < 20250101000000
), tagged AS (
  SELECT ts, tone, ticker FROM base,
    UNNEST([
      IF(REGEXP_CONTAINS(orgs, r'\b(walmart de méxico|walmex)\b'), 'WALMEX.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banorte|grupo financiero banorte)\b'), 'GFNORTEO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo méxico)\b'), 'GMEXICOB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(femsa)\b'), 'FEMSAUBD.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(cemex)\b'), 'CEMEXCPO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del pacífico)\b'), 'GAPB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del sureste)\b'), 'ASURB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo aeroportuario del centro norte)\b'), 'OMAB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo bimbo)\b'), 'BIMBOA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(gruma)\b'), 'GRUMAB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(kimberly\-clark de méxico)\b'), 'KIMBERA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(coca\-cola femsa)\b'), 'KOFUBL.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(arca continental)\b'), 'AC.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo alfa)\b'), 'ALFAA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(alsea)\b'), 'ALSEA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banbajío)\b'), 'BBAJIOO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(bolsa mexicana de valores)\b'), 'BOLSAA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(becle|josé cuervo)\b'), 'CUERVO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo elektra)\b'), 'ELEKTRA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo carso)\b'), 'GCARSOA1.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(grupo financiero inbursa)\b'), 'GFINBURO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(genomma lab)\b'), 'LABB.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(el puerto de liverpool)\b'), 'LIVEPOLC-1.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(megacable)\b'), 'MEGACPO.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(orbia)\b'), 'ORBIA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(peñoles)\b'), 'PE&OLES.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(promotora y operadora de infraestructura)\b'), 'PINFRA.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(quálitas)\b'), 'Q.MX', NULL),
      IF(REGEXP_CONTAINS(orgs, r'\b(banregio)\b'), 'RA.MX', NULL)
    ]) AS ticker
  WHERE ticker IS NOT NULL AND tone IS NOT NULL AND (ends_with_mx OR src = 'eleconomista.com.mx' OR src = 'expansion.mx' OR src = 'elfinanciero.com.mx' OR src = 'milenio.com' OR src = 'jornada.com.mx' OR src = 'reforma.com' OR src = 'eluniversal.com.mx' OR src = 'excelsior.com.mx' OR src = 'informador.mx' OR src = 'forbes.com.mx' OR src = 'elsoldemexico.com.mx')
), loc_t AS (
  SELECT ticker, tone, DATETIME(ts, 'America/Mexico_City') AS lt FROM tagged
)
SELECT
  IF(EXTRACT(HOUR FROM lt) >= 15, DATE_ADD(DATE(lt), INTERVAL 1 DAY), DATE(lt)) AS sesion,
  ticker, AVG(tone) AS tono, COUNT(*) AS n
FROM loc_t GROUP BY sesion, ticker ORDER BY sesion, ticker
