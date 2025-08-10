# app.py

import yfinance as yf
import smtplib
import ssl
import time
from email.message import EmailMessage
from typing import List, Dict, Optional

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_apscheduler import APScheduler

# --- Configuration ---
# You can move these to a separate config file or environment variables
SENDER_EMAIL = "tranquoctuan3112001@gmail.com"
SENDER_PASSWORD = "qdmj fnvc baiq dpfj" # Use an app password for security

class Config:
    """App configuration."""
    SCHEDULER_API_ENABLED = True

# --- Flask App Initialization ---
app = Flask(__name__)
app.config.from_object(Config())
app.secret_key = 'a_super_secret_key_for_flashing_messages' # Needed for flash messages

# --- Scheduler Initialization ---
scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

# In-memory store for tickers that have already triggered an alert for a specific user.
# NOTE: This is a simple solution. For a production app, use a database (e.g., Redis, SQLite)
# to ensure alerts aren't lost if the server restarts.
alerted_tickers_store = {}

# --- Helper Functions (Adapted from your original script) ---

def get_vietnam_stock_price(ticker_symbols: List[str]) -> Dict[str, Optional[float]]:
    """Fetches current prices for a list of Vietnamese stock tickers."""
    prices = {}
    for symbol in ticker_symbols:
        formatted_symbol = f"{symbol.upper()}.VN"
        try:
            stock = yf.Ticker(formatted_symbol)
            # Use 'regularMarketPrice' or 'currentPrice' as fallback
            current_price = stock.info.get('regularMarketPrice') or stock.info.get('currentPrice')
            if current_price:
                prices[symbol.upper()] = current_price
            else:
                print(f"Could not find price for {formatted_symbol}")
                prices[symbol.upper()] = None
        except Exception as e:
            print(f"Error fetching {formatted_symbol}: {e}")
            prices[symbol.upper()] = None
    return prices

def send_email_notification(recipient_email: str, subject: str, body: str):
    """Sends an email notification."""
    if not SENDER_EMAIL or SENDER_EMAIL == "your_email@gmail.com":
        print("[ERROR] Email credentials are not configured.")
        return

    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = recipient_email

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        print(f"Alert email sent successfully to {recipient_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")

# --- Background Job ---

def check_prices_job(ticker_benchmarks: Dict[str, float], recipient_email: str):
    """
    This is the function that the scheduler will run periodically.
    It checks prices and sends an email if a benchmark is breached.
    """
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Running background check for {recipient_email}...")
    
    # Initialize the alert set for this user if it doesn't exist
    if recipient_email not in alerted_tickers_store:
        alerted_tickers_store[recipient_email] = set()

    ticker_symbols = list(ticker_benchmarks.keys())
    stock_prices = get_vietnam_stock_price(ticker_symbols)

    for ticker, price in stock_prices.items():
        if price is None:
            continue

        benchmark = ticker_benchmarks.get(ticker)
        print(f"Checking {ticker}: Current price is {price}, Benchmark is {benchmark}")
        if benchmark is not None and price <= benchmark:
            # Check if we have already sent an email for this user and ticker
            if ticker not in alerted_tickers_store.get(recipient_email, set()):
                print(f"ALERT! {ticker} price ({price}) is below benchmark ({benchmark}) for {recipient_email}.")
                subject = f"Stock Price Alert: {ticker}"
                body = f"Heads up!\n\nThe price of {ticker} has fallen to {price:,.0f} VND, which is at or below your benchmark of {benchmark:,.0f} VND."
                send_email_notification(recipient_email, subject, body)
                # Add the ticker to the user's alerted set to prevent re-sending
                alerted_tickers_store[recipient_email].add(ticker)
        else:
            # If the price goes back up, we can remove it from the alerted set to allow future alerts
            if ticker in alerted_tickers_store.get(recipient_email, set()):
                print(f"RESET: {ticker} price ({price}) is now above benchmark. Re-enabling alerts for {recipient_email}.")
                alerted_tickers_store[recipient_email].remove(ticker)


# --- Flask Routes ---

@app.route('/', methods=['GET'])
def index():
    """Display the main page with the input form."""
    return render_template('index.html')


@app.route('/start', methods=['POST'])
def start_monitoring():
    """Handles form submission, validates input, and schedules the job."""
    recipient_email = request.form.get('email')
    tickers_str = request.form.get('tickers')
    benchmarks_str = request.form.get('benchmarks')

    if not all([recipient_email, tickers_str, benchmarks_str]):
        flash("Error: All fields are required.", "danger")
        return redirect(url_for('index'))

    # Parse and clean up input
    tickers = [t.strip().upper() for t in tickers_str.split(',')]
    benchmarks = [b.strip() for b in benchmarks_str.split(',')]

    if len(tickers) != len(benchmarks):
        flash("Error: The number of tickers must match the number of benchmark prices.", "danger")
        return redirect(url_for('index'))

    try:
        # Create the dictionary mapping tickers to float benchmark prices
        ticker_benchmarks = {ticker: float(price) for ticker, price in zip(tickers, benchmarks)}
    except ValueError:
        flash("Error: Please ensure all benchmark prices are valid numbers.", "danger")
        return redirect(url_for('index'))
    
    # A unique ID for the job to prevent duplicates for the same user
    job_id = f'monitor_{recipient_email}'
    
    # Remove existing job for this user before adding a new one
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        print(f"Removed existing job with ID: {job_id}")

    # Add the new background job to run every 5 minutes
    scheduler.add_job(
        id=job_id,
        func=check_prices_job,
        trigger='interval',
        seconds=10, # Using 5 minutes is more respectful to the API than 5 seconds
        args=[ticker_benchmarks, recipient_email]
    )

    print(f"Successfully scheduled job '{job_id}' for tickers: {list(ticker_benchmarks.keys())}")
    
    # Reset alert history for this user since they are setting a new list
    if recipient_email in alerted_tickers_store:
        del alerted_tickers_store[recipient_email]

    return redirect(url_for('success'))


@app.route('/success')
def success():
    """Displays a success message after the form is submitted."""
    return render_template('success.html')

if __name__ == '__main__':
    # Running in debug mode is fine for development
    app.run(debug=True)