"""Optional market data. Keep individual outages separate from the price feed."""
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

def read(url):
    with urlopen(Request(url, headers={'User-Agent':'WeeklyWatchlist/1.0'}), timeout=20) as response:
        return response.read()

def rows(url):
    for row in BeautifulSoup(read(url), 'html.parser').select('tr'):
        cells = [c.get_text('',strip=True) for c in row.select('td')]
        if len(cells) >= 2:
            yield cells

def parsed(value):
    try:
        return datetime.strptime(value,'%b %d, %Y').date().isoformat()
    except ValueError:
        return None

def company(key, prices):
    url = 'https://stockanalysis.com/stocks/'+key.lower()+'/'
    fields, events = {}, {}
    for page in ['statistics/', 'financials/', 'dividend/']:
        try:
            for row in rows(url+page):
                label,value = row[:2]
                if page=='statistics/':
                    if label in ['Earnings Date','Ex-Dividend Date'] and parsed(value):
                        events[label]=parsed(value)
                    if label in ['Market Cap','PE Ratio','Forward PE','Profit Margin','Gross Margin',
                                 'Debt / Equity','Total Debt','Free Cash Flow','Dividend Yield','Payout Ratio',
                                 'Owned by Institutions (%)','Price/FFO Ratio','Price/AFFO Ratio','Revenue']:
                        fields[label]=value
                elif page=='financials/' and label=='Revenue Growth':
                    fields['Revenue growth (YoY)']=value
                    break
                elif page=='dividend/' and len(row)>=4 and parsed(label):
                    events['Ex-Dividend Date']=max(events.get('Ex-Dividend Date',''),parsed(label))
                    if parsed(row[3]):
                        events['Payment']=parsed(row[3])
                    break
        except Exception as error:
            print('::warning::', key,page,type(error).__name__)
    closes=[v for d,v in prices if d >= (datetime.fromisoformat(prices[-1][0])-timedelta(weeks=52)).date().isoformat()]
    fields['52-week closing range']=f'${min(closes):.2f} – ${max(closes):.2f}'
    return dict(metrics=fields,events=events)

if __name__=='__main__':
    today=datetime.now(ZoneInfo('America/New_York')).date()
    stocks=json.loads(Path('site/prices.json').read_text())
    index={}
    try:
        data=read('https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500')
        for day,value in csv.reader(data.decode().splitlines()):
            if (today-timedelta(days=405)).isoformat()<=day<=today.isoformat() and value not in ('','.'):
                index[day]=float(value)
    except Exception as error:
        print('::warning::S&P 500 unavailable',type(error).__name__)
    source = "FRED"
    if len(index)<240 or max(index)<(today-timedelta(days=5)).isoformat():
        try:
            url="https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=2y&interval=1d"
            series=json.loads(read(url))['chart']['result'][0]
            fallback={}
            for stamp,value in zip(series['timestamp'],series['indicators']['quote'][0]['close']):
                day=datetime.fromtimestamp(stamp,ZoneInfo("America/New_York")).date()
                if value and today-timedelta(days=405)<=day<=today:
                    fallback[day.isoformat()]=round(value,2)
            if len(fallback)>=240 and (len(index)<240 or max(fallback)>max(index)):
                index,source=fallback,"Yahoo Finance"
        except Exception as error:
            print('::warning::Backup index unavailable',type(error).__name__)
    if len(index)<200:
        raise ValueError('Missing S&P 500 history')
    info={k:company(k,v['prices']) for k,v in stocks.items()}
    Path('site/market.json').write_text(json.dumps(dict(index=index,source=source,stocks=info,date=str(today))))
