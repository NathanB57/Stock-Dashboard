function renderResearch(card, snapshots, stocks, rates, fmt, mount) {
  const data = key => snapshots[key]?.data
  const checked = key => snapshots[key]?.checked ? 'Checked '+fmt(snapshots[key].checked) : 'Unavailable'
  function add(parent, tag, label='', cls='') {
    const node = document.createElement(tag)
    node.textContent = label
    node.className = cls
    parent.append(node)
    return node
  }
  function link(parent, label, url) {
    if (!url?.startsWith('https://')) return
    const a = add(parent,'a',label+' ↗')
    a.href = url
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
  }
  function panel(parent, title) {
    const box = add(parent,'details','','health research')
    add(box,'summary',title)
    return box
  }
  const grid = parent => add(parent,'div','','signals')
  const usd = n => n.toLocaleString('en-US',{style:'currency',currency:'USD'})
  const signed = n => (n>0?'+':'')+n.toFixed(2)+'%'
  function tile(parent,title,value) {
    const cell = add(parent,'div','','signal')
    add(cell,'small',title)
    add(cell,'div',value??'Unavailable','signalValue')
    return cell
  }
  const pulse = add(card,'section','','research pulse')
  card.querySelector('.indexgrid')?.after(pulse)
  const fear = data('fear')
  const gauge = add(pulse,'div','','signal')
  add(gauge,'h3','Fear & Greed')
  if (fear) {
    add(gauge,'div',fear.score+' / 100 · '+fear.rating,'signalValue')
    const bar = add(gauge,'div','','mood')
    add(bar,'i').style.left=fear.score+'%'
    const ends = add(gauge,'div','','row')
    add(ends,'small','Extreme fear')
    add(ends,'small','Extreme greed')
    link(gauge,'CNN index · '+fmt(fear.date),'https://github.com/whit3rabbit/fear-greed-data')
  } else add(gauge,'small','Reading unavailable')
  const heat = add(pulse,'div')
  add(heat,'h3','S&P 500 sector heatmap')
  const sectors = data('sectors')
  if (sectors) {
    add(heat,'small','Daily price change · Select Sector SPDR ETFs · '+fmt(sectors.date))
    const cells = add(heat,'div','','heatmap')
    for (const [symbol,name,move] of sectors.rows.slice().sort((a,b)=>b[2]-a[2])) {
      const cell = add(cells,'a',name)
      cell.href='https://finance.yahoo.com/quote/'+symbol+'/'
      cell.title=symbol+' · '+name
      const shade = Math.min(1,Math.abs(move)/2)
      cell.style.backgroundColor=move===0?'#293237':
        'hsl('+(move>0?156:353)+' 55% '+(14+shade*18)+'%)'
      add(cell,'div',signed(move))
    }
  } else add(heat,'small','Sector prices unavailable')
  function spark(cell, prices) {
    const ns = 'http://www.w3.org/2000/svg'
    const svg = document.createElementNS(ns,'svg')
    const line = document.createElementNS(ns,'polyline')
    const min = Math.min(...prices), span = Math.max(...prices)-min
    svg.setAttribute('viewBox','0 0 200 36')
    svg.setAttribute('preserveAspectRatio','none')
    svg.setAttribute('aria-hidden','true')
    line.setAttribute('points',prices.map((p,i)=>[i*200/(prices.length-1),span?33-30*(p-min)/span:18].join(',')).join(' '))
    line.setAttribute('stroke',prices.at(-1)>=prices[0]?'var(--lime)':'#ff9686')
    line.setAttribute('fill','none')
    line.setAttribute('stroke-width','2')
    svg.append(line)
    cell.append(svg)
  }

  const section = add(card,'section','','health research')
  add(section,'h3','Market sentiment')
  add(section,'small','Yahoo Finance · Price changes over one session, one week and one month')
  const signals = grid(section)
  for (const [key,name] of Object.entries({'%5EVIX':'VIX volatility index','DX-Y.NYB':'U.S. Dollar Index','CL=F':'WTI crude futures','GC=F':'Gold futures','BTC-USD':'Bitcoin'})) {
    const series = data(key)
    if (!series?.length) { tile(signals,name); continue }
    const [day,last] = series.at(-1)
    const cell = tile(signals,name,key.includes('=')||key==='BTC-USD'?usd(last):last.toFixed(2))
    const prior = days => series.filter(([date])=>Date.parse(date)<=Date.parse(day)-days*86400000).at(-1)
    spark(cell,series.slice(-30).map(row=>row[1]))
    const changes = add(cell,'div','','moves')
    for (const [label,row] of [['1D',series.at(-2)],['1W',prior(7)],['1M',prior(30)]]) {
      const col = add(changes,'div')
      add(col,'small',label)
      if (row) add(col,'span',signed(100*(last/row[1]-1)),last>=row[1]?'gain':'loss')
      else add(col,'span','—')
    }
    add(cell,'small',fmt(day))
  }
  const ten = rates?.rows?.['10 Yr'], two = rates?.rows?.['2 Yr']
  if (ten && two) {
    const spread = Math.round((ten[0]-two[0])*100)
    const cell = tile(signals,'10Y minus 2Y Treasury',(spread>0?'+':'')+spread+' bp')
    add(cell,'div',spread<0?'Inverted curve':spread?'Positive spread':'Flat curve')
    add(cell,'small',(ten[1]-two[1]).toFixed(0)+' bp daily change · '+fmt(rates.date))
  } else tile(signals,'10Y minus 2Y Treasury')

  const expanded = panel(section,'Full-size interactive charts')
  expanded.addEventListener('toggle',()=>{
    if (!expanded.open) return
    if (expanded.querySelector('.instrument')) {
      window.dispatchEvent(new Event('resize'))
      return
    }
    const instruments = [
      ['%5EVIX','VIX','VIX Volatility Index','Points'],
      ['DX-Y.NYB','DXY','U.S. Dollar Index','Points'],
      ['CL=F','CL','WTI Crude Oil Futures','USD per barrel'],
      ['GC=F','GC','Gold Futures','USD per troy ounce'],
      ['BTC-USD','BTC','Bitcoin','USD']
    ]
    for (const [code,symbol,name,unit] of instruments) {
      const prices = data(code)
      if (!prices || prices.length < 2) continue
      const root = document.getElementById('stock').content.firstElementChild.cloneNode(true)
      root.className = 'instrument'
      root.setAttribute('aria-label',name)
      expanded.append(root)
      mount(root,symbol,{name,prices,indicator:{code,unit,points:unit==='Points'}},{},{})
    }
  })

  const economy = add(card,'section','','health research')
  add(economy,'h3','U.S. economic releases')
  const releases = grid(economy)
  for (const [key,title] of Object.entries({fed:'Fed funds target',cpi:'CPI · Consumer prices',ppi:'PPI · Producer prices',gdp:'Real GDP',empsit:'Unemployment'})) {
    const item = key==='fed'?data(key)?.[0]:data(key)
    const cell = tile(releases,title,item?.value)
    if (!item) continue
    add(cell,'div',item.note||item.action)
    link(cell,key==='fed'?fmt(item.date):item.date,item.url)
  }
  const history = panel(economy,'Recent Federal Reserve decisions')
  for (const item of data('fed')||[]) {
    const row = add(history,'div','','filing')
    add(row,'div',item.action+' · '+item.value)
    link(row,fmt(item.date),item.url)
  }
  if (!data('fed')) add(history,'small','Statements unavailable')

  function insiders(parent,key,title,scope) {
    const outer = panel(parent,title)
    const basket = snapshots.baskets?.[key]
    const names = basket || [key.replace(/Trades$/,'')]
    const covered = names.filter(symbol=>data('history_'+symbol))
    const source = covered.flatMap(symbol=>data('history_'+symbol)).sort((a,b)=>b.date.localeCompare(a.date))
    const datesChecked = covered.map(symbol=>snapshots['history_'+symbol].checked).sort()
    const end = datesChecked.at(-1) || snapshots[key]?.checked
    if (!end) { add(outer,'small','History unavailable'); return }
    const controls = add(outer,'div','','windows')
    const box = add(outer,'div')
    const options = ['30 days','90 days','1 year']
    function select(label) {
      for (const button of controls.children) button.setAttribute('aria-pressed',button.textContent===label)
      box.replaceChildren()
      outer.querySelector('.flow')?.remove()
      const cutoff = new Date(end+'T00:00:00Z')
      if (label==='1 year') cutoff.setUTCFullYear(cutoff.getUTCFullYear()-1)
      else cutoff.setUTCDate(cutoff.getUTCDate()-parseInt(label))
      cutoff.setUTCDate(cutoff.getUTCDate()+1)
      const start = cutoff.toISOString().slice(0,10)
      const list = source.filter(t=>t.date>=start && t.date<=end)
      add(box,'small',fmt(start)+' – '+fmt(end)+' · Nasdaq · Values estimated from shares × reported price')
      if (covered.some(s=>snapshots['history_'+s].fallback))
        add(box,'small','Finviz supplements saved Nasdaq history. Recent coverage may be partial.')
      if (basket) add(box,'small','Fixed sample only · '+covered.join(', '))
      if (covered.length<names.length) add(box,'small','Missing history · '+names.filter(n=>!covered.includes(n)).join(', '))
      if (datesChecked[0] && datesChecked[0]!==end) add(box,'small','Oldest refresh · '+fmt(datesChecked[0]))
      if (!list.length) {
        const note=covered.length?'No reported buys or sales':'History unavailable'
        add(outer.querySelector('summary'),'span',label+' · '+note,'flow')
        add(box,'p',note)
        return
      }
      report(box,outer,list,label,basket)
    }
    for (const label of options) add(controls,'button',label).onclick=()=>select(label)
    select('30 days')
    const recent = data(key)
    if (recent?.length) {
      const archive = panel(outer,'Recent SEC filings · separate feed')
      add(archive,'small',scope+' · Finviz · '+checked(key)+' · Independent of the selected period')
      filings(archive,recent)
    }
  }
  function report(box,outer,list,period,basket) {
    const totals = {Buy:0, Sale:0}
    const counts = {Buy:0, Sale:0}
    let missing = 0
    for (const t of list) {
      const value = String(t.value).replaceAll(',','').trim()
      if (!/^\d+(?:\.\d+)?$/.test(value)) { missing++; continue }
      totals[t.action] += Math.round(Number(value)*100)
      counts[t.action]++
    }
    const money = cents => (cents/100).toLocaleString('en-US',{
      style:'currency',currency:'USD',minimumFractionDigits:2
    })
    const net = totals.Buy-totals.Sale
    const dates = list.map(t=>t.date).sort()
    const span = dates[0]===dates.at(-1)?fmt(dates[0]):fmt(dates[0])+' – '+fmt(dates.at(-1))
    add(box,'small',list.length+' reported trades · '+span)
    if (missing) add(box,'small',missing+' without a reported dollar value excluded from totals.')
    if (missing < list.length) {
      const direction = net>0?'Net buying':net<0?'Net selling':'Balanced'
      const label = direction+' · '+money(Math.abs(net))
      add(outer.querySelector('summary'),'span',period+' · '+(basket?'Sample · ':'')+label,'flow '+(net>0?'gain':net<0?'loss':''))
      const cells = grid(box)
      tile(cells,'Purchases ('+counts.Buy+')',money(totals.Buy))
      tile(cells,'Sales ('+counts.Sale+')',money(totals.Sale))
      tile(cells,direction,money(Math.abs(net)))
    }
    filings(box,list)
  }
  function filings(box,list) {
    let rows = box
    for (const [i,t] of list.entries()) {
      if (i===10) rows = panel(box,'Show '+(list.length-10)+' more trades')
      const row = add(rows,'div','','filing')
      const who = add(row,'div',t.symbol+' · '+t.name)
      add(who,'small',t.role+' · '+fmt(t.date))
      const action = add(row,'div',(t.automatic?'Automatic sale':t.action)+' · '+(t.value?'$'+t.value:'Value unavailable'),t.action==='Buy'?'gain':'loss')
      add(action,'small',t.shares+' shares')
      link(row,t.url.includes('nasdaq.com')?'Nasdaq':'Form 4',t.url)
    }
  }
  insiders(card,'sp','S&P 500 · Insider activity','S&P 500 constituents in a recent market-wide sample of purchases and sales')
  insiders(card,'nasdaq','Nasdaq · Insider activity','Nasdaq-listed common stocks in the same sample, a proxy for the Composite')
  for (const [key,stock] of Object.entries(stocks)) {
    const parent = document.getElementById(key)?.querySelector('.health')?.parentElement
    if (!parent) continue
    const a = data(key)
    const box = panel(parent,'Analyst ratings & price targets'+(a?' · '+a.rating:''))
    if (a) {
      const price = stock.prices.at(-1)[1]
      const targets = grid(box)
      for (const [i,title] of ['Low','Average','High'].entries()) {
        const cell = tile(targets,title+' · 12 months',usd(a.targets[i]))
        add(cell,'small',signed(100*(a.targets[i]/price-1))+' vs. close')
      }
      const counts = add(box,'div','','ratingCounts')
      for (const [label,count] of Object.entries(a.counts)) add(counts,'span',label+' · '+count)
      link(box,'Stock Analysis · '+checked(key),a.url)
    } else add(box,'p','Analyst coverage unavailable.')
    insiders(parent,key+'Trades','Insider activity','Latest reported buys and sales · Excludes option exercises and grants')
  }
}
