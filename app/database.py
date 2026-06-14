import sqlite3
from flask import g

DATABASE = 'xeno_crm.db'

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            DATABASE,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db(app):
    with app.app_context():
        db = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")

        db.executescript("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id     TEXT PRIMARY KEY,
                name            TEXT NOT NULL,
                email           TEXT UNIQUE NOT NULL,
                phone           TEXT,
                age             INTEGER,
                gender          TEXT,
                city            TEXT,
                signup_date     TEXT NOT NULL,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id        TEXT PRIMARY KEY,
                customer_id     TEXT NOT NULL,
                product_name    TEXT NOT NULL,
                category        TEXT NOT NULL,
                amount          REAL NOT NULL,
                order_date      TEXT NOT NULL,
                created_at      TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (customer_id) 
                    REFERENCES customers(customer_id)
            );

            CREATE TABLE IF NOT EXISTS segments (
                segment_id      TEXT PRIMARY KEY,
                name            TEXT NOT NULL,
                description     TEXT,
                filter_type     TEXT NOT NULL,
                filter_rules    TEXT NOT NULL,
                customer_count  INTEGER DEFAULT 0,
                ai_query        TEXT,
                created_at      TEXT DEFAULT (datetime('now')),
                updated_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS campaigns (
                campaign_id         TEXT PRIMARY KEY,
                name                TEXT NOT NULL,
                segment_id          TEXT,
                channel             TEXT NOT NULL,
                message_template    TEXT NOT NULL,
                status              TEXT DEFAULT 'draft',
                ai_generated        INTEGER DEFAULT 0,
                ai_reasoning        TEXT,
                predicted_reach     INTEGER,
                predicted_conversion REAL,
                created_at          TEXT DEFAULT (datetime('now')),
                launched_at         TEXT,
                completed_at        TEXT,
                FOREIGN KEY (segment_id) 
                    REFERENCES segments(segment_id)
            );

            CREATE TABLE IF NOT EXISTS communications (
                comm_id         TEXT PRIMARY KEY,
                campaign_id     TEXT NOT NULL,
                customer_id     TEXT NOT NULL,
                channel         TEXT NOT NULL,
                message         TEXT NOT NULL,
                status          TEXT DEFAULT 'pending',
                sent_at         TEXT,
                updated_at      TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (campaign_id) 
                    REFERENCES campaigns(campaign_id),
                FOREIGN KEY (customer_id) 
                    REFERENCES customers(customer_id)
            );

            CREATE TABLE IF NOT EXISTS communication_events (
                event_id        TEXT PRIMARY KEY,
                comm_id         TEXT NOT NULL,
                event_type      TEXT NOT NULL,
                event_data      TEXT,
                received_at     TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (comm_id) 
                    REFERENCES communications(comm_id)
            );

            CREATE INDEX IF NOT EXISTS idx_orders_customer
                ON orders(customer_id);
            CREATE INDEX IF NOT EXISTS idx_orders_date
                ON orders(order_date);
            CREATE INDEX IF NOT EXISTS idx_comms_campaign
                ON communications(campaign_id);
            CREATE INDEX IF NOT EXISTS idx_comms_status
                ON communications(status);
        """)

        db.commit()
        db.close()

    app.teardown_appcontext(close_db)