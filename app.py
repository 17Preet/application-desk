"""Single-user, local job application tracker. Python 3.10+."""
import csv
import io
import secrets
import sqlite3
from contextlib import closing
from datetime import date
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'applications.sqlite3'
TOKEN = secrets.token_urlsafe()
STAGES = ('Applied', 'Interview', 'Offer', 'Closed')

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS jobs(
        id INTEGER PRIMARY KEY, company TEXT NOT NULL, role TEXT NOT NULL,
        applied TEXT NOT NULL, stage TEXT NOT NULL, UNIQUE(company,role,applied))""")

def change(db, path, form):
    if path == '/add':
        company, role = (form[k].strip() for k in ('company', 'role'))
        day = date.fromisoformat(form['applied'])
        if day > date.today() or not all(0 < len(v) <= 80 for v in (company, role)):
            raise ValueError
        db.execute("INSERT INTO jobs(company,role,applied,stage) VALUES (?,?,?,?)",
                   (company, role, day.isoformat(), 'Applied'))
    elif path == '/stage' and form['stage'] in STAGES:
        db.execute("UPDATE jobs SET stage=? WHERE id=?", (form['stage'], int(form['id'])))
    elif path == '/delete':
        db.execute("DELETE FROM jobs WHERE id=?", (int(form['id']),))
    else:
        raise ValueError

def jobs(db, q='', stage=''):
    return db.execute("""SELECT * FROM jobs
        WHERE (instr(lower(company),lower(?)) OR instr(lower(role),lower(?)))
        AND (?='' OR stage=?) ORDER BY applied DESC,id DESC""", (q,q,stage,stage)).fetchall()

def export(rows):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['ID','Company','Role','Applied','Stage'])
    for row in rows:
        writer.writerow(["'" + str(v) if str(v).lstrip().startswith(('=', '+', '-', '@')) else v for v in row])
    return out.getvalue().encode('utf-8-sig')

def options(stage):
    return ''.join(f'<option {"selected" if s==stage else ""}>{s}</option>' for s in STAGES)

def page(rows, q, stage, message=''):
    token = f'<input type=hidden name=token value="{TOKEN}">'
    cards = ''.join(f'<article>{s}<strong>{sum(r[4]==s for r in rows)}</strong></article>' for s in STAGES)
    table = ''
    for i, company, role, day, status in rows:
        hidden = token + f'<input type=hidden name=id value="{i}">'
        table += f"""<tr><td>{escape(company)}</td><td>{escape(role)}</td><td>{day}</td>
        <td><form method=post action="/stage">{hidden}<select aria-label="Stage" name=stage>{options(status)}</select>
        <button>Save</button></form></td><td><form method=post action="/delete" onsubmit="return confirm('Delete this application?')">
        {hidden}<button class=warn>Delete</button></form></td></tr>"""
    today = date.today()
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
    <title>Application Desk</title><style>{(ROOT/'theme.css').read_text()}td form{{margin:0}}td{{white-space:normal;overflow-wrap:anywhere}}</style>
    <main><header><small>JOB SEARCH / LOCAL WORKSPACE</small><h1>Application Desk</h1>
    <p>Track applications from first contact to offer.</p></header>
    <p role=alert>{message}</p><section><h2>New application</h2>
    <form action="/add" method=post>{token}
    <label>Company<input name=company maxlength=80 required placeholder="Company name"></label>
    <label>Position<input name=role maxlength=80 required placeholder="Job title"></label>
    <label>Applied on<input name=applied type=date required max="{today}" value="{today}"></label>
    <button>Add application</button></form></section>
    <nav><form action="/"><input name=q aria-label="Search" placeholder="Company or position" value="{escape(q)}">
    <select name=stage aria-label="Filter stage"><option value="">All stages</option>{options(stage)}</select>
    <button>Filter</button></form><a href="/">Reset</a><a href="/export">Export all CSV</a></nav>
    <div class=grid>{cards}</div><section><h2>Applications · {len(rows)} results</h2>
    <table><thead><tr><th>Company<th>Position<th>Applied<th>Stage<th>Action</thead><tbody>
    {table or '<tr><td colspan=5>No matches yet. Add an application or reset filters.</td></tr>'}</tbody></table>
    </section><footer>Counts follow your filters. Your records stay in the local SQLite database.</footer></main></html>""".encode()

class Handler(BaseHTTPRequestHandler):
    def send(self, data, code=200, kind='text/html; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        if kind == 'text/csv':
            self.send_header('Content-Disposition', 'attachment; filename=applications.csv')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        params = dict(parse_qsl(url.query))
        q, stage = params.get('q',''), params.get('stage','')
        with closing(sqlite3.connect(DB)) as db:
            if url.path == '/export':
                return self.send(export(jobs(db)), kind='text/csv')
            if url.path != '/':
                return self.send_error(404)
            self.send(page(jobs(db,q,stage), q, stage))

    def do_POST(self):
        with closing(sqlite3.connect(DB)) as db:
            try:
                n = int(self.headers.get('Content-Length','0'))
                if not 0 < n <= 8192:
                    raise ValueError
                form = dict(parse_qsl(self.rfile.read(n).decode()))
                if form.get('token') != TOKEN:
                    return self.send_error(403)
                with db:
                    change(db, self.path, form)
            except (KeyError, ValueError, sqlite3.IntegrityError, OverflowError):
                return self.send(page(jobs(db),'','','Check for duplicate entries, missing details or a future date.'),400)
        self.send_response(303)
        self.send_header('Location','/')
        self.end_headers()

if __name__ == '__main__':
    with closing(sqlite3.connect(DB)) as db:
        init(db)
    print('Open http://127.0.0.1:8765/ in your browser. Press Ctrl+C to stop.', flush=True)
    HTTPServer(('127.0.0.1',8765), Handler).serve_forever()
