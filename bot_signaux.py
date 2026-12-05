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

