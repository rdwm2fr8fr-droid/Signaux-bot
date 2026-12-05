import os
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
import yfinance as yf

TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["TG_CHAT_ID"]

SYMBOLS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "XAUUSD (Or)": "GC=F",
    "BTCUSD": "BTC-USD",
}
INTERVAL = "15m"
CANDLE_MIN = 15
FRESH_MIN = 25
FAST, SLOW, RSI_N, ATR_N = 9, 21, 14, 14
SL_ATR, TP_ATR = 1.5, 3.0


def rsi(close, n):
    d = close.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def atr(df, n):
    r1 = df.High - df.Low
    r2 = (df.High - df.Close.shift()).abs()
    r3 = (df.Low - df.Close.shift()).abs()
    tr = pd.concat([r1, r2, r3], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def analyse(name, ticker):
    df = yf.Ticker(ticker).history(period="5d", interval=INTERVAL)
    if len(df) < SLOW + 5:
        return None
    df = df.iloc[:-1]

    df["fast"] = df.Close.ewm(span=FAST, adjust=False).mean()
    df["slow"] = df.Close.ewm(span=SLOW, adjust=False).mean()
    df["rsi"] = rsi(df.Close, RSI_N)
    df["atr"] = atr(df, ATR_N)

    last, prev = df.iloc[-1], df.iloc[-2]

    close_time = df.index[-1].to_pydatetime() + timedelta(minutes=CANDLE_MIN)
    now = datetime.now(timezone.utc)
    if now - close_time.astimezone(timezone.utc) > timedelta(minutes=FRESH_MIN):
        return None

    price, a = last.Close, last.atr
    if prev.fast <= prev.slow and last.fast > last.slow and last.rsi > 50:
        side, sl, tp = "BUY 🟢", price - SL_ATR * a, price + TP_ATR * a
    elif prev.fast >= prev.slow and last.fast < last.slow and last.rsi < 50:
        side, sl, tp = "SELL 🔴", price + SL_ATR * a, price - TP_ATR * a
    else:
        return None

    return (
        f"📊 Signal {side}\n"
        f"Actif : {name}\n"
        f"Prix : {price:.5f}\n"
        f"SL : {sl:.5f}\n"
        f"TP : {tp:.5f}\n"
        f"RSI : {last.rsi:.0f} | Timeframe : {INTERVAL}\n"
        f"⚠️ Signal indicatif, pas un conseil financier."
    )


def send(text):
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=20,
    )
    print("Telegram:", r.status_code, r.text)


def main():
    for name, ticker in SYMBOLS.items():
        try:
            msg = analyse(name, ticker)
            if msg:
                send(msg)
        except Exception as e:
            print(f"Erreur {name}: {e}")


if __name__ == "__main__":
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        send("Bot activé ✅ Je surveille EURUSD, GBPUSD, USDJPY, l'or et BTC.")
    main()
