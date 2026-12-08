-- Inspo: pictures, videos and notes pinned to boards. `skyydb` applies this file every time it runs, so it
-- only creates what's missing; views and triggers are rebuilt so edits here take effect.
-- A board is a tag, so something can be on several; the app keeps everything on at least one. The pictures and videos are files in inspo/ (next to
-- this folder), named after their contents; the rows here only point at them.

CREATE TABLE IF NOT EXISTS items (
    id     INTEGER PRIMARY KEY,
    file   TEXT NOT NULL DEFAULT '',  -- a picture's or video's name in inspo/ (empty = a note)
    text   TEXT NOT NULL DEFAULT '',  -- the note, or a picture's caption
    source TEXT NOT NULL DEFAULT '',  -- the link it came from
    added  TEXT NOT NULL DEFAULT (date('now', 'localtime'))
           CHECK (added GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    CHECK (file <> '' OR trim(text) <> '' OR trim(source) <> '')
);

CREATE TABLE IF NOT EXISTS tags (
    name TEXT PRIMARY KEY COLLATE NOCASE CHECK (trim(name) <> '')
);

CREATE TABLE IF NOT EXISTS item_tags (
    item_id INTEGER NOT NULL REFERENCES items (id),
    tag     TEXT NOT NULL COLLATE NOCASE REFERENCES tags (name),
    PRIMARY KEY (item_id, tag)
);
CREATE INDEX IF NOT EXISTS item_tags_tag ON item_tags (tag);

-- The order the boards were dragged into; the page opens on the first. Boards not in it go last, A to Z
CREATE TABLE IF NOT EXISTS board_order (name TEXT PRIMARY KEY COLLATE NOCASE, position INTEGER NOT NULL);

-- Two boards to start with, made once: delete them and they stay deleted
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT OR IGNORE INTO tags (name)
SELECT column1 FROM (VALUES ('body'), ('ui')) WHERE NOT EXISTS (SELECT 1 FROM settings WHERE key = 'started');
INSERT OR IGNORE INTO settings (key, value) VALUES ('started', '1');

DROP TRIGGER IF EXISTS item_tags_new_tag;
CREATE TRIGGER item_tags_new_tag BEFORE INSERT ON item_tags
BEGIN
    INSERT OR IGNORE INTO tags (name) VALUES (NEW.tag);
END;

-- Renaming a board renames it on its items; deleting a board or an item removes their links
DROP TRIGGER IF EXISTS tags_rename;
CREATE TRIGGER tags_rename AFTER UPDATE OF name ON tags
BEGIN
    UPDATE item_tags SET tag = NEW.name WHERE tag = OLD.name;
    UPDATE OR REPLACE board_order SET name = NEW.name WHERE name = OLD.name;
END;
DROP TRIGGER IF EXISTS tags_delete;
CREATE TRIGGER tags_delete AFTER DELETE ON tags
BEGIN
    DELETE FROM item_tags WHERE tag = OLD.name;
    DELETE FROM board_order WHERE name = OLD.name;
END;
DROP TRIGGER IF EXISTS items_delete;
CREATE TRIGGER items_delete AFTER DELETE ON items
BEGIN
    DELETE FROM item_tags WHERE item_id = OLD.id;
END;
