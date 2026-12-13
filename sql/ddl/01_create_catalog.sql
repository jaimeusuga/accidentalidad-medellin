-- ==========================================
-- Prooyecto: Accidentalidad Vial Medellín
-- Archivo: 01_create_catalog.sql
-- Propósito: Crear el catalogo principal del proyecto
-- Plataforma: Databricks - Unity Caatalog
-- ==========================================

CREATE CATALOG IF NOT EXISTS accidentalidad_vial
COMMENT    'Catalogo principal del proyecto de análisis de accidentalidad vial en Medellín'

SHOW CATALOGS;

DESCRIBE CATALOG EXTENDED accidentalidad_vial;