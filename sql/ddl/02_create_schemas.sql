
-- ============================================================
-- Proyecto: Accidentalidad vial en Medellín
-- Archivo: 02_create_schemas.sql
-- Objetivo: Crear los esquemas de Unity Catalog
-- Catalogo: accidentalidad_vial
-- ============================================================

-- Seleccionar el catalogo del proyecto
USE CATALOG accidentalidad_vial;

-- Zona de archivos originales
CREATE SCHEMA IF NOT EXISTS landing
COMMENT 'Zona de recepcion y organizacion de archivos originales';

-- Capa Bronze: ingesta inicial
CREATE SCHEMA IF NOT EXISTS bronze
COMMENT 'Datos ingeridos desde las fuentes originales en formato Delta';

-- Capa Silver: limpieza e integracion
CREATE SCHEMA IF NOT EXISTS silver
COMMENT 'Datos depurados, estandarizados e integrados';

-- Capa Gold: datos analiticos
CREATE SCHEMA IF NOT EXISTS gold
COMMENT 'Datos curados para analisis, indicadores y visualizacion';


SHOW SCHEMAS IN accidentalidad_vial;