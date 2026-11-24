-- Equipos guardados por el usuario. Viven en su propio esquema para que la recarga del catálogo
-- (public) no los toque: toda FK hacia el catálogo es DEFERRABLE, así load_all puede vaciar y
-- volver a llenar las tablas dentro de una transacción y la FK se revisa recién al commit
-- (si la recarga deja a un equipo huérfano, se revierte toda la carga).
CREATE SCHEMA teams;

CREATE TABLE teams.team (
    id          bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text        NOT NULL,
    format      text        NOT NULL DEFAULT 'champions',
    notes       text,
    created_at  timestamptz DEFAULT now(),
    updated_at  timestamptz DEFAULT now()
);

CREATE TABLE teams.member (
    team_id     bigint   NOT NULL REFERENCES teams.team ON DELETE CASCADE,
    slot        smallint NOT NULL CHECK (slot BETWEEN 1 AND 6),
    pokemon_id  integer  NOT NULL REFERENCES public.pokemon
                         ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    ability_id  integer  NOT NULL REFERENCES public.abilities
                         ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    item_id     integer           REFERENCES public.items
                         ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    nature_id   integer  NOT NULL REFERENCES public.natures
                         ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    nickname    text,
    level       smallint NOT NULL DEFAULT 50 CHECK (level BETWEEN 1 AND 100),
    PRIMARY KEY (team_id, slot)
);

CREATE TABLE teams.member_move (
    team_id    bigint   NOT NULL,
    slot       smallint NOT NULL,
    move_slot  smallint NOT NULL CHECK (move_slot BETWEEN 1 AND 4),
    move_id    integer  NOT NULL REFERENCES public.moves
                        ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    PRIMARY KEY (team_id, slot, move_slot),
    FOREIGN KEY (team_id, slot) REFERENCES teams.member ON DELETE CASCADE
);

CREATE TABLE teams.member_stat (
    team_id  bigint   NOT NULL,
    slot     smallint NOT NULL,
    stat_id  integer  NOT NULL REFERENCES public.stats
                      ON DELETE NO ACTION DEFERRABLE INITIALLY IMMEDIATE,
    points   integer  NOT NULL CHECK (points >= 0),
    PRIMARY KEY (team_id, slot, stat_id),
    FOREIGN KEY (team_id, slot) REFERENCES teams.member ON DELETE CASCADE
);

-- Las formas solo de combate (megas, Aegislash filo, etc.) no se pueden guardar en un equipo:
-- se rechazan igual al insertar que al cambiar el Pokémon de un miembro.
CREATE FUNCTION teams.reject_battle_only() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    form_identifier text;
BEGIN
    SELECT f.identifier INTO form_identifier
    FROM public.pokemon_forms f
    WHERE f.pokemon_id = NEW.pokemon_id AND f.is_default AND f.is_battle_only;
    IF FOUND THEN
        RAISE EXCEPTION 'forma solo de combate: %', form_identifier
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END
$$;

CREATE TRIGGER member_reject_battle_only
    BEFORE INSERT OR UPDATE OF pokemon_id ON teams.member
    FOR EACH ROW EXECUTE FUNCTION teams.reject_battle_only();
