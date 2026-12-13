
-- Proyecto: Accidentalidad vial en Medellín
-- Objetivo: Crear el volumen para archivos originales

CREATE VOLUME IF NOT EXISTS
    accidentalidad_vial.landing.source_files
COMMENT 'Almacenamiento de archivos originales de las fuentes del proyecto';


DESCRIBE VOLUME accidentalidad_vial.landing.source_files;
