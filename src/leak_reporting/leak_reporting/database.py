"""Historique des fuites dans une base SQLite (un simple fichier).

Permet de suivre chaque fuite d'une ronde à l'autre : première détection,
dernière détection, nombre de fois vue, réparée ou non.
"""
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

STATUS_OPEN = 'ouverte'
STATUS_REPAIRED = 'reparee'

_SCHEMA = """
CREATE TABLE IF NOT EXISTS leaks (
    id               TEXT PRIMARY KEY,
    inspection_point TEXT NOT NULL,
    x REAL NOT NULL, y REAL NOT NULL, z REAL NOT NULL,
    flow_l_min       REAL NOT NULL,
    confidence       REAL NOT NULL,
    image_path       TEXT,
    first_seen       TEXT NOT NULL,
    last_seen        TEXT NOT NULL,
    times_seen       INTEGER NOT NULL,
    status           TEXT NOT NULL,
    repaired_on      TEXT
)
"""


@dataclass
class LeakRecord:
    id: str
    inspection_point: str
    x: float
    y: float
    z: float
    flow_l_min: float
    confidence: float
    image_path: str
    first_seen: str
    last_seen: str
    times_seen: int
    status: str = STATUS_OPEN
    repaired_on: Optional[str] = None


class LeakDatabase:
    def __init__(self, path: str):
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(_SCHEMA)
        self._conn.commit()

    def close(self):
        self._conn.close()

    def upsert(self, leak_id: str, inspection_point: str, x: float, y: float, z: float,
               flow_l_min: float, confidence: float, image_path: str = '',
               times_seen: int = 1, when: Optional[datetime] = None) -> None:
        """Ajoute une nouvelle fuite ou met à jour une fuite connue.

        Une fuite marquée réparée puis détectée à nouveau est rouverte.
        """
        now = (when or datetime.now()).isoformat(timespec='seconds')
        existing = self.get(leak_id)
        if existing is None:
            self._conn.execute(
                'INSERT INTO leaks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (leak_id, inspection_point, x, y, z, flow_l_min, confidence, image_path,
                 now, now, times_seen, STATUS_OPEN, None))
        else:
            self._conn.execute(
                'UPDATE leaks SET x=?, y=?, z=?, flow_l_min=?, confidence=?, '
                'image_path=COALESCE(NULLIF(?, \'\'), image_path), last_seen=?, '
                'times_seen=MAX(times_seen + 1, ?), status=?, repaired_on=NULL WHERE id=?',
                (x, y, z, flow_l_min, confidence, image_path, now, times_seen,
                 STATUS_OPEN, leak_id))
        self._conn.commit()

    def mark_repaired(self, leak_id: str, when: Optional[datetime] = None) -> bool:
        day = (when or datetime.now()).isoformat(timespec='seconds')
        cur = self._conn.execute(
            'UPDATE leaks SET status=?, repaired_on=? WHERE id=?', (STATUS_REPAIRED, day, leak_id))
        self._conn.commit()
        return cur.rowcount == 1

    def get(self, leak_id: str) -> Optional[LeakRecord]:
        row = self._conn.execute('SELECT * FROM leaks WHERE id=?', (leak_id,)).fetchone()
        return LeakRecord(**dict(row)) if row else None

    def list(self, status: Optional[str] = STATUS_OPEN) -> List[LeakRecord]:
        if status is None:
            rows = self._conn.execute('SELECT * FROM leaks ORDER BY id').fetchall()
        else:
            rows = self._conn.execute(
                'SELECT * FROM leaks WHERE status=? ORDER BY id', (status,)).fetchall()
        return [LeakRecord(**dict(r)) for r in rows]
