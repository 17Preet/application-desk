import unittest
import app
import sqlite3

class TestDesk(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        app.init(self.db)
        self.entry = dict(company='Sample', role='Developer', applied='2026-01-01')
        app.change(self.db,'/add',self.entry)

    def test_search_stage_delete(self):
        app.change(self.db,'/stage',dict(id='1',stage='Interview'))
        self.assertEqual(len(app.jobs(self.db,'dev','Interview')),1)
        self.assertFalse(app.jobs(self.db,'','Applied'))
        app.change(self.db,'/delete',dict(id='1'))
        self.assertFalse(app.jobs(self.db))

    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            app.change(self.db,'/add',self.entry)

    def test_invalid(self):
        for bad in [dict(company=' '),dict(applied='9999-01-01')]:
            with self.assertRaises(ValueError):
                app.change(self.db,'/add',self.entry | bad)
        with self.assertRaises(ValueError):
            app.change(self.db,'/stage',dict(id='1',stage='unknown'))

    def test_csv(self):
        self.assertIn(b"'=1",app.export([['=1']]))
        self.assertIn(b'Developer',app.export(app.jobs(self.db)))
