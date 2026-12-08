# Expense-Tracker
# Expense Tracker

A phone-friendly expense tracker built with Flask and SQLite.

## Features
- Add, list, filter, and delete expenses
- Filter by category and month
- Summary by category
- SQLite storage so data survives restarts
- Mobile-first responsive UI

## Run locally

    pip install -r requirements.txt
    python app.py

Open http://localhost:5000 on your computer.
On your phone (same Wi-Fi), open http://YOUR-LOCAL-IP:5000.

## Production

    pip install waitress
    waitress-serve --host=0.0.0.0 --port=5000 app:app

Or with the included Dockerfile:

    docker build -t expense-tracker .
    docker run -p 5000:5000 -e SECRET_KEY=change-me expense-tracker

## Environment variables

| Name | Purpose | Default |
|------|---------|---------|
| SECRET_KEY | Flask session signing key | random per run |
| DB_FILE | SQLite file path | expenses.db |
| PORT | Listening port | 5000 |
| FLASK_DEBUG | Set to 1 to enable debug | off |

## License

MIT
