"""Scarica o aggiorna l'universo del Value Screener. Uso: python aggiorna_universo.py [--russell]"""
import sys
from modules import universo as U
idx = ["sp500", "ftsemib", "sx5e", "dax", "cac", "asia", "extra"] + (["r2000"] if "--russell" in sys.argv else [])
df = U.costruisci(idx, progress=lambda i, n, t: print(f"\r{i}/{n} {t:<12}", end="", flush=True))
print(f"\nFatto: {len(df)} titoli salvati in data/universo.pkl")
