-- Esquema do banco do Supercomputador PedroNet
-- Banco local SQLite: supercomputador.db
-- Tabelas: nos e trabalhos.

CREATE TABLE IF NOT EXISTS nos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    rack TEXT NOT NULL,
    cpu_nucleos INTEGER NOT NULL,
    memoria_gb INTEGER NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trabalhos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    no_id INTEGER NOT NULL,
    prioridade TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (no_id) REFERENCES nos (id)
);
