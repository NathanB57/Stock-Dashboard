function marketOverview(data,fmt){
 const card=document.createElement('article')
 card.className='overview'
 const add=(parent,tag,text,cls='')=>{
  const node=document.createElement(tag)
  node.className=cls
  node.textContent=text
  parent.append(node)
  return node
 }
 const link=(parent,text,url)=>{
  const a=add(parent,'a',text)
  if(url.startsWith('https://'))a.href=url
  a.target='_blank';a.rel='noopener noreferrer'
 }
 const {indices,rates,news}=data
 const head=add(card,'div','','row')
 add(head,'h2','Market Overview')
 if(indices){
  add(head,'small','Closing prices · '+fmt(indices.date))
  const grid=add(card,'div','','indexgrid')
  for(const [name,item] of Object.entries(indices.rows)){
   const pane=add(grid,'div','','benchmark')
   link(pane,name+' ↗',item.url)
   add(pane,'div',item.close.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),'level')
   const returns=add(pane,'div','','returns')
   for(const [label,value] of [['1 week',item.week],['1 month',item.month]]){
    const cell=add(returns,'div','')
    add(cell,'small',label)
    add(cell,'span',value==null?'—':(value>0?'+':'')+value.toFixed(2)+'%',value>0?'gain':value<0?'loss':'')
   }
  }
 }else add(card,'p','Index data unavailable.')
 add(card,'h3','U.S. market news')
 if(indices){
  const [n,s]=Object.values(indices.rows)
  if(n.week!=null&&s.week!=null){
   const gap=Math.abs(n.week-s.week)
   const direction=n.week>0&&s.week>0?'Both indexes rose':n.week<0&&s.week<0?'Both indexes fell':'The indexes finished mixed'
   add(card,'p',direction+' over the past week. '+(gap<0.005?'Their weekly returns matched.':(n.week>s.week?'The Nasdaq Composite':'The S&P 500')+' led by '+gap.toFixed(2)+' percentage points.'))
  }
 }
 if(!news?.length)add(card,'small','Recent headlines unavailable.')
 for(const story of news||[]){
  const line=add(card,'div','','story')
  link(line,story.title,story.url)
  add(line,'small',story.source+' · '+fmt(story.date))
 }
 const heading=add(card,'div','','row treasury')
 add(heading,'h3','U.S. Treasury yields')
 link(heading,'U.S. Treasury ↗','https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve')
 if(rates&&Object.keys(rates.rows).length){
  add(card,'small',fmt(rates.date)+' vs. '+fmt(rates.prior)+' · 1 bp = 0.01 percentage point')
  const grid=add(card,'div','','yieldgrid')
  for(const [term,[rate,bp]] of Object.entries(rates.rows)){
   const cell=add(grid,'div','')
   add(cell,'small',term.toLowerCase())
   add(cell,'div',rate.toFixed(2)+'%','rate')
   add(cell,'span',bp>0?'↑ +'+bp+' bp':bp<0?'↓ '+bp+' bp':'Unchanged',bp>0?'gain':bp<0?'loss':'')
  }
 }else add(card,'p','Treasury data unavailable.')
 return card
}
