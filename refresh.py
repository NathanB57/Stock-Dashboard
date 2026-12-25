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

def session(symbol, day):
    """Sample regular-session five-minute bar opens. Daily closes anchor both ends."""
    try:
        url=f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=5d&interval=5m'
        with urlopen(Request(url,headers={'User-Agent':'WeeklyWatchlist/1.0'}),timeout=12) as response:
            data=json.load(response)['chart']['result'][0]
        points={}
        for stamp,value in zip(data['timestamp'],data['indicators']['quote'][0]['open']):
            t=datetime.fromtimestamp(stamp,now.tzinfo)
            clock=t.strftime('%H:%M')
            if str(t.date())==day and '09:30'<=clock<'16:00' and value and math.isfinite(value) and value>0:
                points[clock]=round(value,4)
        # Some feeds append a closing print on early-close days.
        if '13:00' in points and max(points)=='13:00':
            del points['13:00']
        if len(points)>=30 and min(points)=='09:30' and max(points) in ('12:45','12:50','12:55','15:45','15:50','15:55'):
            return points
    except Exception as error:
        print('::warning::Intraday feed unavailable',symbol,type(error).__name__)
    return {}

benchmarks={}
for symbol,stock in out.items():
    day=stock['prices'][-1][0]
    if day not in benchmarks:
        benchmarks[day]=session('%5EGSPC',day)
    stock['session']=session(symbol,day)
    stock['benchmark']=benchmarks[day]

Path('site/prices.json').write_text(json.dumps(out))
