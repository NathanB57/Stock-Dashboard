import json, math, re, time
from pathlib import Path
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen

now = datetime.now(ZoneInfo("America/New_York"))
cutoff = now.date() if now.hour >= 16 else now.date()-timedelta(days=1)
out = {}
for ticker, name in json.loads(Path('tickers.json').read_text()).items():
    assert re.fullmatch('[A-Z][A-Z.-]{0,9}',ticker)
    for attempt in range(3):
        try:
            with urlopen(Request(f'https://stockanalysis.com/api/symbol/s/{ticker}/history?range=5Y',headers={"User-Agent":"WeeklyWatchlist/1.0"}),timeout=30) as response:
                raw = json.load(response)['data']
            prices = {row['t']: float(row['c']) for row in raw
                      if cutoff-timedelta(days=400) <= date.fromisoformat(row['t']) <= cutoff and row.get('c')}
            data = sorted(prices.items())
            if len(data)<2 or any(not math.isfinite(p) or p<=0 for _,p in data):
                raise ValueError("Invalid price history")
            if (cutoff-date.fromisoformat(data[-1][0])).days>4:
                raise ValueError("Stale quote")
            out[ticker] = dict(name=name, prices=data)
            break
        except Exception:
            if attempt==2: raise
            time.sleep(5)
assert out
Path('site/prices.json').write_text(json.dumps(out))
