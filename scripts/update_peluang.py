"""Ambil data harga untuk Radar Peluang Akademi Trader.
Dijalankan oleh GitHub Actions. Hasil: data/watchlist.json
D1 untuk semua instrumen, H4 (dari data 1 jam) untuk forex dan emas.
Kalau sebuah instrumen gagal diambil, instrumen itu dilewati.
Kalau semuanya gagal, file lama tidak ditimpa."""
import json, os, sys, datetime as dt
import pandas as pd
import yfinance as yf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "data", "tickers.json")
OUT = os.path.join(ROOT, "data", "watchlist.json")
N = 150

TV = {"GC=F": "OANDA:XAUUSD", "SI=F": "OANDA:XAGUSD"}

def tv_symbol(sym, kind):
    if sym in TV: return TV[sym]
    if kind == "saham": return "IDX:" + sym.replace(".JK", "")
    if kind == "forex": return "FX:" + sym.replace("=X", "")
    return sym

def show_name(sym, kind):
    if kind == "saham": return sym.replace(".JK", "")
    if kind == "forex": return sym.replace("=X", "")
    return {"GC=F": "XAUUSD", "SI=F": "XAGUSD"}.get(sym, sym)

def digits(kind, price):
    if kind == "saham": return 0
    if price >= 1000: return 2
    if price >= 20: return 3
    return 5

def pack(df, kind):
    df = df[["Open", "High", "Low", "Close"]].dropna()
    df = df[(df["High"] >= df["Low"]) & (df["Close"] > 0)]
    df = df.tail(N)
    if len(df) < 40: return None
    d = digits(kind, float(df["Close"].iloc[-1]))
    r = lambda s: [round(float(x), d) if d else int(round(float(x))) for x in s]
    t = [int(pd.Timestamp(x).timestamp()) for x in df.index]
    return {"t": t, "o": r(df["Open"]), "h": r(df["High"]), "l": r(df["Low"]), "c": r(df["Close"])}

def to_h4(df1h):
    df1h = df1h[["Open", "High", "Low", "Close"]].dropna()
    if df1h.index.tz is None: df1h.index = df1h.index.tz_localize("UTC")
    df1h = df1h.tz_convert("UTC")
    return df1h.resample("4h", origin="epoch").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()

def one(sym, period, interval):
    try:
        df = yf.download(sym, period=period, interval=interval, auto_adjust=False, progress=False, threads=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df
    except Exception as e:
        print("gagal", sym, interval, e, file=sys.stderr); return None

def build_item(sym, name, kind, d1, h1):
    item = {"sym": show_name(sym, kind), "yahoo": sym, "name": name, "kind": kind, "tv": tv_symbol(sym, kind), "tf": {}}
    if d1 is not None and len(d1):
        p = pack(d1, kind)
        if p: item["tf"]["D1"] = p
    if kind != "saham" and h1 is not None and len(h1):
        p = pack(to_h4(h1), kind)
        if p: item["tf"]["H4"] = p
    return item if item["tf"] else None

def main():
    cfg = json.load(open(CFG, encoding="utf-8"))
    items = []
    for kind in ("saham", "forex", "emas"):
        for sym, name in cfg.get(kind, {}).items():
            d1 = one(sym, "1y", "1d")
            h1 = one(sym, "60d", "1h") if kind != "saham" else None
            it = build_item(sym, name, kind, d1, h1)
            if it: items.append(it)
            else: print("dilewati", sym, file=sys.stderr)
    if not items:
        print("Tidak ada data yang berhasil diambil, file lama dipertahankan.", file=sys.stderr); return 1
    out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "sumber": "Yahoo Finance via yfinance (emas/perak memakai kontrak berjangka COMEX sebagai acuan)", "items": items}
    with open(OUT, "w", encoding="utf-8") as f: json.dump(out, f, separators=(",", ":"))
    print("tersimpan", len(items), "instrumen")
    return 0

if __name__ == "__main__":
    sys.exit(main())
