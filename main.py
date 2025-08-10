# First, you need to install the yfinance library if you haven't already:
# pip install yfinance
# You may also need to configure your email to allow "less secure apps" or use an app-specific password.

import yfinance as yf
import time
import smtplib
import ssl
from email.message import EmailMessage
from typing import List, Dict, Optional, Union

def get_vietnam_stock_price(ticker_symbols: List[str]) -> Dict[str, Optional[float]]:
    """
    Fetches the current prices for a list of stocks on the Vietnamese market.

    Args:
        ticker_symbols (List[str]): A list of stock ticker symbols (e.g., ['SHS', 'BVB', 'BSI']).
                                    The function automatically adds the '.VN' suffix to each symbol.

    Returns:
        Dict[str, Optional[float]]: A dictionary where keys are the ticker symbols
                                    and values are the current prices. Returns None for a price
                                    if a stock is not found or an error occurs.
    """
    prices = {}
    
    for symbol in ticker_symbols:
        # Ensure the ticker symbol has the correct suffix for the Vietnam stock exchange
        formatted_symbol = symbol.upper()
        if not formatted_symbol.endswith('.VN'):
            formatted_symbol = f"{formatted_symbol}.VN"
        
        try:
            # Create a Ticker object for the specified stock
            stock = yf.Ticker(formatted_symbol)
            
            # Get the stock's most recent information.
            info = stock.info
            
            # Extract the current price from the info dictionary.
            current_price = info.get('currentPrice')
            
            if current_price:
                print(f"Successfully fetched price for {formatted_symbol}")
                prices[symbol.upper()] = current_price
            else:
                print(f"Could not find current price for {formatted_symbol}. It might not be a valid ticker or the market is closed.")
                prices[symbol.upper()] = None
        except Exception as e:
            print(f"An error occurred while fetching {formatted_symbol}: {e}")
            prices[symbol.upper()] = None

    return prices


def send_email_notification(recipient_email: str, subject: str, body: str):
    """
    Sends an email notification using SMTP.

    Args:
        recipient_email (str): The email address to send the notification to.
        subject (str): The subject of the email.
        body (str): The body content of the email.
    """
    # NOTE: You need to fill in your email and password here.
    # For security, consider using environment variables or a separate configuration file.
    # If using Gmail, you may need an app password if 2FA is enabled.
    sender_email = "tranquoctuan3112001@gmail.com"  
    sender_password = "qdmj fnvc baiq dpfj"

    if sender_email == "your_email@gmail.com":
        print("\n[ERROR]: Please update the sender_email and sender_password variables to use this feature.")
        return

    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = recipient_email

    try:
        # Create a secure SSL context
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print(f"Email sent successfully to {recipient_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")


def get_vietnam_stock_prices_periodically(
    ticker_benchmarks: Dict[str, float], 
    recipient_email: str,
    interval_seconds: int = 5
):
    """
    Fetches and prints the current prices for a list of stocks every N seconds
    and sends an email if the price is below a benchmark. Emails are sent only once per stock per breach.

    Args:
        ticker_benchmarks (Dict[str, float]): A dictionary mapping ticker symbols
                                              to their benchmark prices.
        recipient_email (str): The email address to send notifications to.
        interval_seconds (int): The interval in seconds to wait between each fetch.
    """
    ticker_symbols = list(ticker_benchmarks.keys())
    alerted_tickers = set() # Use a set to track which tickers have already triggered an alert
    print(f"Starting to monitor prices for {ticker_symbols} every {interval_seconds} seconds. Press Ctrl+C to stop.")
    
    try:
        while True:
            stock_prices = get_vietnam_stock_price(ticker_symbols)
            
            print("\n" + "="*30 + "\n")
            print(f"Current Stock Prices ({time.strftime('%Y-%m-%d %H:%M:%S')}):")
            for ticker, price in stock_prices.items():
                if price is not None:
                    print(f"The current price of {ticker}.VN is: {price} VND")
                    benchmark = ticker_benchmarks.get(ticker)
                    if benchmark is not None and price <= benchmark:
                        # Check if we have already sent an email for this ticker
                        if ticker not in alerted_tickers:
                            subject = f"PRICE ALERT: {ticker} is below {benchmark} VND"
                            body = f"The current price of {ticker} is {price} VND, which is below your set benchmark of {benchmark} VND."
                            send_email_notification(recipient_email, subject, body)
                            # Add the ticker to the set so we don't send another email for it
                            alerted_tickers.add(ticker)
                else:
                    print(f"Could not retrieve price for {ticker}.VN")
            
            print("\n" + "="*30 + "\n")
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\nStopping price fetching. Exiting.")


# --- Example Usage ---
# Define the list of stocks and their benchmark prices you want to monitor
my_stocks_to_monitor = {
    'SHS': 15000.0,
    'BVB': 12000.0,
    'BSI': 48000.0,
    'VIC': 50000.0
}

# The email address that will receive the notifications
my_email_address = "tranquoctuan31012001@gmail.com"

# Call the new function to get prices every 5 seconds and check benchmarks
get_vietnam_stock_prices_periodically(my_stocks_to_monitor, my_email_address, interval_seconds=5)

