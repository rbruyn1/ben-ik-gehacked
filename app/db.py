import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS personen (
    id INTEGER PRIMARY KEY,
    naam TEXT NOT NULL,
    toestemming INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS identifiers (
    id INTEGER PRIMARY KEY,
    persoon_id INTEGER NOT NULL REFERENCES personen(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('email','telefoon','domein','gebruikersnaam')),
    waarde TEXT NOT NULL,
    laatst_gecontroleerd TEXT,
    UNIQUE (type, waarde)
);
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY,
    identifier_id INTEGER NOT NULL REFERENCES identifiers(id) ON DELETE CASCADE,
    bron TEXT NOT NULL,
    extern_id TEXT NOT NULL,
    titel TEXT,
    datum TEXT,
    data_klassen TEXT,
    eerste_gezien TEXT NOT NULL DEFAULT (datetime('now')),
    status TEXT NOT NULL DEFAULT 'nieuw' CHECK (status IN ('nieuw','gezien','opgelost')),
    UNIQUE (identifier_id, bron, extern_id)
);
"""


def connect(pad="leakmonitor.db"):
    con = sqlite3.connect(pad)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con
