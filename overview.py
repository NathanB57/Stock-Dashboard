"""Collect public end-of-day data independently of the stock reports."""
import csv
import json
import re
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree
from zoneinfo import ZoneInfo
from market import read

ET = ZoneInfo("America/New_York")
TERMS = ("3 Mo", "6 Mo", "1 Yr", "2 Yr", "5 Yr", "10 Yr", "20 Yr", "30 Yr")


def performance(series, end):
    first = end.replace(day=1) - timedelta(days=1)
    month = first.replace(day=min(first.day, end.day))
    def change(target):
        day = max((d for d in series if d <= target), default=None)
        if day and (target-day).days <= 5:
            return round(100*(series[end]/series[day]-1), 2)
    return dict(close=round(series[end],2), week=change(end-timedelta(days=7)), month=change(month))


def indices(now):
    market = json.loads(Path("site/market.json").read_text())
    sp = {date.fromisoformat(d): p for d,p in market["index"].items()}
    cutoff = now.date() - timedelta(days=int(now.hour < 16))
    try:
        data = json.loads(read("https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?range=2y&interval=1d"))["chart"]["result"][0]
        nas = {datetime.fromtimestamp(t,ET).date(): p for t,p in
               zip(data["timestamp"],data["indicators"]["quote"][0]["close"]) if p}
        source = "https://finance.yahoo.com/quote/%5EIXIC/"
    except Exception:
        rows = read("https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM").decode().splitlines()
        nas = {date.fromisoformat(d):float(v) for d,v in csv.reader(rows[1:]) if v not in ("",".")}
        source = "https://fred.stlouisfed.org/series/NASDAQCOM"
    days = sorted(d for d in sp.keys() & nas.keys() if d <= cutoff)
    end = days[-1]
    result = {}
    for name,values,url in [
        ("Nasdaq Composite",nas,source),
        ("S&P 500",sp,"https://fred.stlouisfed.org/series/SP500" if market["source"]=="FRED" else "https://finance.yahoo.com/quote/%5EGSPC/")]:
        result[name] = dict(performance({d:values[d] for d in days},end),url=url)
    return dict(date=str(end),rows=result)


def yields(today):
    history = {}
    for year in (today.year,today.year-1):
        url = f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv"
        try:
            rows = csv.DictReader(read(url).decode("utf-8-sig").splitlines())
            for row in rows:
                day = datetime.strptime(row["Date"],"%m/%d/%Y").date()
                if day <= today:
                    history[day] = row
        except Exception:
            if today.timetuple().tm_yday>7:
                raise
        if len(history)>=2:
            break
    last,prior = sorted(history, reverse=True)[:2]
    rates = {}
    for term in TERMS:
        try:
            rate = float(history[last][term])
            rates[term] = [rate,round(100*(rate-float(history[prior][term])))]
        except (KeyError,ValueError,TypeError):
            continue
    return dict(date=str(last),prior=str(prior),rows=rates)


def news(now):
    stories = []
    for query in ['"Wall Street" "S&P 500"', '"Federal Reserve" inflation US', '"US stocks" Nasdaq']:
        try:
            url = "https://news.google.com/rss/search?q="+quote(query+" when:7d")+"&hl=en-US&gl=US&ceid=US:en"
            items = ElementTree.fromstring(read(url)).findall(".//item")
        except Exception:
            continue
        batch = []
        for item in items:
            source = item.findtext("source","")
            title = item.findtext("title","").removesuffix(" - "+source)
            link = item.findtext("link","")
            try:
                stamp = parsedate_to_datetime(item.findtext("pubDate")).astimezone(ET)
            except (TypeError,ValueError):
                continue
            if not (now-timedelta(days=7)<stamp<=now and link.startswith("https://news.google.com/")):
                continue
            if not re.search(r'Reuters|Associated Press|Bloomberg|CNBC|Wall Street Journal|MarketWatch|Yahoo Finance|Barron|Financial Times|AP News|CNN|New York Times', source,re.I):
                continue
            if re.search(r'futures|live updates|pre.market|stock picks|market open on|should you|to buy',title,re.I):
                continue
            batch.append(dict(title=title,source=source,url=link,date=str(stamp.date())))
        for article in sorted(batch,key=lambda a:a["date"],reverse=True):
            if all(article["title"]!=s["title"] for s in stories):
                stories.append(article)
                break
    return sorted(stories,key=lambda a:a["date"],reverse=True)


if __name__=="__main__":
    now=datetime.now(ET)
    overview={}
    for name,task,arg in [('indices',indices,now),('rates',yields,now.date()),('news',news,now)]:
        try:
            overview[name]=task(arg)
        except Exception as error:
            print('::warning::',name,type(error).__name__)
    Path("site/overview.json").write_text(json.dumps(overview))
