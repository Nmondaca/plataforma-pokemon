-- Se recrea alembic_version con su fila para que Alembic pueda borrarla al terminar.
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
CREATE TABLE alembic_version (
    version_num varchar(32) NOT NULL PRIMARY KEY
);
INSERT INTO alembic_version (version_num) VALUES ('0001');
