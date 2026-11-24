DROP VIEW v_move_description, v_ability_description, v_item_description;
DROP TABLE move_effect_prose, ability_prose, item_prose,
           ability_flavor_text, move_flavor_text, item_flavor_text,
           pokemon_dex_numbers, pokedexes,
           pokemon_form_names, pokemon_forms,
           item_names, items, item_categories,
           nature_names, natures;
-- Al quitar la columna se elimina también su índice (items y natures ya no existen).
ALTER TABLE pokemon   DROP COLUMN showdown_id;
ALTER TABLE moves     DROP COLUMN showdown_id;
ALTER TABLE abilities DROP COLUMN showdown_id;
