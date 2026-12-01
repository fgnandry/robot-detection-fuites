from datetime import datetime

from leak_reporting.cost import CostParameters
from leak_reporting.database import STATUS_REPAIRED, LeakDatabase
from leak_reporting.report import build_report, write_report


def make_db():
    db = LeakDatabase(':memory:')
    db.upsert('L-0001', 'P1', 1, 2, 3, 50, 0.9, when=datetime(2026, 1, 1))
    db.upsert('L-0002', 'P2', 4, 5, 2, 200, 0.8, when=datetime(2026, 1, 1))
    return db


def test_mise_a_jour_fuite_connue():
    db = make_db()
    db.upsert('L-0001', 'P1', 1.1, 2, 3, 60, 0.95, when=datetime(2026, 2, 1))
    leak = db.get('L-0001')
    assert leak.times_seen == 2
    assert leak.flow_l_min == 60
    assert leak.first_seen.startswith('2026-01-01')
    assert leak.last_seen.startswith('2026-02-01')


def test_reparation_puis_reapparition():
    db = make_db()
    assert db.mark_repaired('L-0001')
    assert [l.id for l in db.list()] == ['L-0002']
    assert db.get('L-0001').status == STATUS_REPAIRED
    db.upsert('L-0001', 'P1', 1, 2, 3, 40, 0.9)
    assert {l.id for l in db.list()} == {'L-0001', 'L-0002'}


def test_rapport_trie_par_cout():
    db = make_db()
    doc, total, count = build_report(db.list(), CostParameters(8000, 0.11, 0.15))
    assert count == 2
    assert total == 792 * 2.5  # 250 l/min au total
    assert doc.index('L-0002') < doc.index('L-0001')


def test_rapport_echappe_le_html():
    db = LeakDatabase(':memory:')
    db.upsert('<script>', 'P1', 0, 0, 0, 10, 0.5)
    doc, _, _ = build_report(db.list(), CostParameters())
    assert '<script>' not in doc


def test_ecriture_rapport(tmp_path):
    path, _, count = write_report(make_db().list(), CostParameters(), str(tmp_path))
    assert count == 2
    assert open(path, encoding='utf-8').read().startswith('<!doctype html>')
