"""Refresh independent, dated research snapshots for Pages."""
import csv
import json
import re
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from market import read

TODAY = datetime.now(ZoneInfo('America/New_York')).date().isoformat()
SITE = Path('site/research.json')


def page(url):
    return BeautifulSoup(read(url), 'html.parser')


def text(node):
    return ' '.join(node.get_text(' ', strip=True).split())


def analyst(symbol):
    url = f'https://stockanalysis.com/stocks/{symbol.lower()}/forecast/'
    soup = page(url)
    rating = re.search(r'consensus rating of "([^"]+)"', text(soup.main))[1]
    rows = [[text(c) for c in row.select('td')] for row in soup.select('table tr')]
    prices = next(row for row in rows if row and row[0] == 'Price')
    counts = {row[0]: int(row[-1]) for row in rows if row and row[0] in
              ('Strong Buy', 'Buy', 'Hold', 'Sell', 'Strong Sell')}
    if len(counts) != 5:
        raise ValueError('Rating distribution unavailable')
    targets = [float(prices[i].strip('$').replace(',', '')) for i in (1, 2, 4)]
    return dict(rating=rating, counts=counts, targets=targets, url=url)


def trades(symbol=None):
    url = 'https://finviz.com/' + ('quote.ashx?t=' + symbol if symbol else 'insidertrading.ashx')
    result = []
    links = page(url).select('a[href*="sec.gov/Archives"]')
    if not links:
        raise ValueError('No SEC filings found')
    for link in links:
        row = [text(c) for c in link.find_parent('tr').find_all('td', recursive=False)]
        if len(row) != (9 if symbol else 10):
            continue
        ticker = symbol or row.pop(0).split()[-1]
        name, role, day, action, price, shares, value, _, _ = row
        if action not in ('Buy', 'Sale'):
            continue
        date = datetime.strptime(day, "%b %d '%y").date().isoformat()
        result.append(dict(symbol=ticker, name=name, role=role, date=date, action=action,
                           shares=shares, value=value, url=link['href'].replace('http:', 'https:')))
    return sorted(result, key=lambda x: x['date'], reverse=True)


def members(index):
    if index == 'sp':
        soup = page('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')
        names = {text(c).replace('.', '-') for c in soup.select('#constituents tr td:first-child')}
    else:
        lines = read('https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt').decode().splitlines()
        names = {r['Symbol'] for r in csv.DictReader(lines, delimiter='|')
                 if r['Test Issue'] == r['ETF'] == 'N' and
                 re.search('common stock|ordinary shares', r['Security Name'], re.I)}
    if len(names) < 490:
        raise ValueError('Incomplete directory')
    return names


def quotes(symbol):
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/' + symbol
    data = json.loads(read(url+'?range=3mo&interval=1d'))['chart']['result'][0]
    zone = ZoneInfo(data['meta']['exchangeTimezoneName'])
    series = {datetime.fromtimestamp(t, zone).date().isoformat(): round(p, 4)
              for t, p in zip(data['timestamp'], data['indicators']['quote'][0]['close']) if p}
    if len(series) < 2:
        raise ValueError('Missing quotes')
    return list(series.items())[-35:]


def fed():
    base = 'https://www.federalreserve.gov'
    soup = page(base+'/monetarypolicy/fomccalendars.htm')
    urls = sorted({a['href'] for a in soup.select('a[href]')
                   if re.fullmatch(r'/newsevents/pressreleases/monetary\d{8}a.htm', a['href'])}, reverse=True)
    results = []
    for path in urls[:3]:
        day = datetime.strptime(path[-13:-5], '%Y%m%d').date().isoformat()
        for p in page(base+path).select('p'):
            line = text(p)
            decision = re.search(r'(raise|lower|maintain|reduce) the target range for the federal funds rate', line)
            if not decision:
                continue
            bounds = re.findall(r'(\d+(?:-\d/\d)?) to (\d+(?:-\d/\d)?) percent', line)
            if bounds:
                rates = [float(sum(map(Fraction, x.split('-')))) for x in bounds[-1]]
                action = {'raise': 'Raised', 'maintain': 'Held'}.get(decision[1], 'Lowered')
                results.append(dict(date=day, value=f'{rates[0]:.2f}–{rates[1]:.2f}%', action=action, url=base+path))
                break
    if not results:
        raise ValueError('No Fed statements parsed')
    return results


def release(key):
    if key == 'gdp':
        url = 'https://www.bea.gov/data/gdp/gross-domestic-product'
        soup = page(url)
        row = text(soup.table)
        q, value = re.search(r'(Q\d \d{4}).*?([+−-]?\d+\.\d+%)', row).groups()
        return dict(date=q, value=value, note='Real GDP · annualized quarterly change', url=url)
    url = f'https://www.bls.gov/news.release/{key}.nr0.htm'
    # Use the public series API because release HTML blocks hosted runners.
    def observations(series):
        api = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'
        rows = json.loads(read(api+series))['Results']['series'][0]['data']
        return {int(r['year'])*12 + int(r['period'][1:])-1: float(r['value'])
                for r in rows if r['period'] != 'M13' and r['value'] != '-'}

    if key == 'empsit':
        unemployment = observations('LNS14000000')
        latest = max(unemployment)
        value = f'{unemployment[latest]:.1f}%'
        note = 'Seasonally adjusted'
    else:
        raw, adjusted = {'cpi': ('CUUR0000SA0', 'CUSR0000SA0'),
                         'ppi': ('WPUFD4', 'WPSFD4')}[key]
        annual = observations(raw)
        monthly = observations(adjusted)
        latest = max(annual.keys() & monthly.keys())
        value = f'{annual[latest]/annual[latest-12]-1:+.1%} YoY'
        note = f'{monthly[latest]/monthly[latest-1]-1:+.1%} MoM · seasonally adjusted'
    period = datetime(latest//12, latest%12+1, 1).strftime('%B %Y')
    return dict(date=period+' report', value=value, note=note, url=url)


def main():
    data = json.loads(SITE.read_text()) if SITE.exists() else {}
    try:
        data.update(json.loads(read('https://nathanb57.github.io/Stock-Dashboard/research.json')))
    except Exception as error:
        print('Previous snapshot unavailable:', error)

    def save(key, fetch, *args):
        try:
            value = fetch(*args)
            data[key] = dict(checked=TODAY, data=value)
            return value
        except Exception as error:
            print(f'::warning::{key}: {error}')
    for symbol in ('%5EVIX', 'DX-Y.NYB', 'CL=F', 'GC=F', 'BTC-USD'):
        save(symbol, quotes, symbol)
    save('fed', fed)
    for key in ('cpi', 'ppi', 'empsit', 'gdp'):
        save(key, release, key)
    for symbol in json.loads(Path('site/prices.json').read_text()):
        save(symbol, analyst, symbol)
        save(symbol+'Trades', lambda: trades(symbol)[:10])
    market = save('recent', trades)
    data.pop('recent', None)
    if market:
        for index in ('sp', 'nasdaq'):
            def matching():
                names = members(index)
                return [t for t in market if t['symbol'] in names][:10]
            save(index, matching)
    SITE.write_text(json.dumps(data, ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
