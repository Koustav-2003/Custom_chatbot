import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / '.env')
url = os.getenv('DATABASE_URL', '').strip()
if not url:
    raise SystemExit('Set DATABASE_URL in your local .env first.')
source = Path(os.getenv('DATA_DIR', 'data')) / 'anushka.db'
if not source.is_file():
    raise SystemExit(f'Local database not found: {source}')
with sqlite3.connect(f'{source.resolve().as_uri()}?mode=ro', uri=True) as db:
    dataset = db.execute('SELECT training,heldout,profile FROM dataset WHERE id=1').fetchone()
    messages = db.execute('SELECT role,text FROM messages ORDER BY id').fetchall()
if not dataset:
    raise SystemExit('Local database has no imported dataset.')
from backend.app.database import connect
with connect() as db:
    if db.execute('SELECT 1 FROM dataset LIMIT 1').fetchone() or db.execute('SELECT 1 FROM messages LIMIT 1').fetchone():
        raise SystemExit('The destination contains data. Nothing was changed; use an empty database.')
    db.execute('INSERT INTO dataset(id,training,heldout,profile) VALUES (1,%s,%s,%s)', dataset)
    for row in messages:
        db.execute('INSERT INTO messages(role,text) VALUES (%s,%s)', row)
print(f'Migrated one dataset and {len(messages)} chat messages. The local database was not changed.')
