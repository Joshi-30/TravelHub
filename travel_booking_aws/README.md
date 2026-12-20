# TravelHub — Travel Booking Platform

A multi-page travel discovery and booking website built with Python Flask, SQLite, and plain HTML/CSS/JavaScript. All backend code is in `app.py`; every page has its own HTML template with internal CSS.

## Run on Windows

1. Extract the ZIP file to a normal folder (do not run it from inside the ZIP).
2. Open that extracted folder in File Explorer, click the address bar, type `cmd`, and press Enter.
3. Run:
   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   py -m pip install -r requirements.txt
   py app.py
   ```
4. Open http://127.0.0.1:5000 in your browser.

macOS/Linux: use `python3 -m venv .venv`, `source .venv/bin/activate`, then `pip install -r requirements.txt` and `python app.py`.

Register an account (password must be at least 8 characters), browse a destination, and make a demo booking. User passwords are hashed with Werkzeug. The local SQLite database is created automatically.

## AWS deployment preparation

- **EC2:** Run Flask behind a production WSGI server such as Gunicorn and a reverse proxy; set `FLASK_SECRET_KEY` to a long random secret. Do not use Flask debug mode in production.
- **IAM:** Attach an EC2 instance role granting only the exact DynamoDB and SNS actions/resources needed. Do not put AWS keys in source code.
- **DynamoDB:** The current demo persists data in SQLite. For AWS, replace the storage helpers/queries in `app.py` with boto3 calls and create Users and Bookings tables (for example, email and booking ID partition keys). Add transactional/idempotent booking writes for production.
- **SNS:** The booking route contains a confirmation-notification integration hook. Configure a topic ARN through environment settings and publish via boto3 only after bookings are committed.
- Configure HTTPS, secure cookies, CSRF protection, rate limiting, backups, and data retention before handling real customer accounts or bookings.

Sample destinations and prices are illustrative. No live inventory or payment processing is connected.
