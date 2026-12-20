# Application Desk

A local job application tracker built with Python, SQLite, HTML and CSS. Search by employer or role, filter by stage and export a spreadsheet-friendly CSV. The stage cards count only matching rows.

## Run

Use Python 3.10+ in this folder. No third-party packages are required.

```sh
python -m unittest -v
python app.py
```

Open http://127.0.0.1:8765/ in a browser. Leave the terminal running. Press Ctrl+C to stop. The database persists between launches.

## Two-minute demo

1. Add Example Labs, Python Developer, with today's date. The new record starts at Applied.
2. Try adding the same entry again. The database rejects duplicate company, role and date combinations.
3. Select Interview on the row and click Save. Filter by Interview, then search for Developer.
4. Export all CSV to see every record regardless of filters. Reset and delete the demo row.

## Design choices

- Each request uses a short-lived SQLite connection. Parameterized SQL binds form values. Successful changes redirect to the list to prevent resubmission on refresh.
- Dates and stages are checked on the server. HTML output escapes text and CSV export prefixes formula-like values.
- test_app.py covers validation, duplicate handling, search, edits, deletion and CSV. test_http.py checks the full HTTP flow with a temporary database.
- This is a single-user learning project with a local HTTP server and no login. Keep it on localhost. Keep applications.sqlite3 and CSV exports private. Upload the clean source files before entering personal data.

## Extension idea

Add a follow-up date and a view of overdue applications. Test empty dates and dates equal to today.
