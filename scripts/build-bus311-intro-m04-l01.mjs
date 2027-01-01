import fs from 'node:fs/promises';
import { slides } from './decks/bus311-intro-m04-l01-content.mjs';
import { deckRuntime } from './deck-runtime.mjs';

const folder = new URL('../01-INTRO/M04/', import.meta.url);
const read = name => fs.readFile(new URL('assets/' + name, folder),'utf8');
const esc = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const pic = (name,alt) => '<img src="assets/'+name+'.png" alt="'+alt+'">';
function vote(id,question,options) {
  return `<div data-interactive="${id}" role="group" aria-label="${question}">
    <strong>${question}</strong><div class="actions">${options.map(t=>'<button aria-pressed="false">'+t+'</button>').join('')}
    <button data-reset>Reset</button></div><output aria-live="polite">Choose one response.</output></div>`;
}
function walkthrough(name,steps) {
  return `<div data-teach="${name}"><div class="actions">${steps.map(s=>'<button aria-pressed="false">'+s+'</button>').join('')}<button data-reset>Reset</button></div>
  <output aria-live="polite">Select a step to trace the calculation.</output></div>`;
}
const pair = (a,b) => '<div><b>'+a+'</b><span>'+b+'</span></div>';
const pairs = lines => lines.flatMap((s,i)=>i%2?[]:[pair(s,lines[i+1])]).join('');
const stats = lines => '<div class="stats">'+pairs(lines)+'</div>';
const list = lines => '<div class="list">'+pairs(lines)+'</div>';
const split = (a,b) => '<div class="split"><div>'+a+'</div><div>'+b+'</div></div>';
const focus = (a,b) => '<div class="focus">'+pair(a,b)+'</div>';
const slider = (id,title,min,max,step,v,formula) => `<label>${title}<output id="${id}-value"></output><input type="range" id="${id}-slider" min="${min}" max="${max}" step="${step}" value="${v}"><small>${formula}</small></label>`;
function layout(page,l) {
  const main=l.slice(0,-1);
  switch(page) {
    case 1: return '<h2>'+l[0]+'</h2><p>'+l[1]+'</p>'+pic('outfitter','Hiking boots and packs in the Harbor Trail store');
    case 2: return '<div class="path">'+pairs(main)+'</div>';
    case 3: case 17: case 21: return split(focus(l[0],l[1]),list(main.slice(2)));
    case 5: return split(pic('backpacks','Backpacks stocked on warehouse shelves'),focus(l[0],l[1])+list(main.slice(2)));
    case 6: case 31: return '<div class="matrix">'+pairs(main)+'</div>';
    case 7: return stats(main)+'<a class="workbook" href="bus311-intro-m04-l01-starter.xlsx" download>Open the starter workbook ↗</a>';
    case 8: return '<div class="sheet">'+main.map(s=>'<span>'+s+'</span>').join('')+'</div>'+vote('denominator','Choose one ROE denominator',['Ending equity','Average equity','Total assets']);
    case 11: return '<div class="bridge">'+pairs(main)+'</div>';
    case 12: return split(focus(l[0],l[1]),'<div class="statement">'+l.slice(2,5).map(s=>'<div>'+s.replace(' $','<b>$')+'</b></div>').join('')+'</div><div class="bars"><span>+$0.50 gross profit</span><span>+$2.50 operating costs</span></div>');
    case 13: return '<div class="factors">'+pairs(main)+'</div><div class="eq">'+l[6]+'</div>'+walkthrough('factors',['Net margin','Asset turnover','Equity multiplier']);
    case 14: return '<div class="identity"><span>Net income / <i>Sales</i></span> × <span><i>Sales</i> / <em>Avg. assets</em></span> × <span><em>Avg. assets</em> / Avg. equity</span></div>'+walkthrough('identity',['Cancel sales','Cancel average assets','Compare with ROE']);
    case 15: return '<div class="lab" data-interactive="dupont"><div>'+slider('margin','Net margin',4,16,1,10,'Net income ÷ sales')+slider('turnover','Asset turnover',0.8,2.2,0.1,1.5,'Sales ÷ average assets')+slider('leverage','Equity multiplier',1.2,3.2,'any',80000/30000,'Average assets ÷ average equity')+'</div><div class="focus">Modeled ROE<b id="roe-output" aria-live="polite"></b><small id="roe-driver"></small><button id="reset-dupont">Reset class example</button></div></div>';
    case 16: case 18: case 30: return list(main);
    case 19: return '<div class="plot">'+[0,2,4].map(i=>{
      const v=parseFloat(l[i].split(' ')[1].replace('−','-'));
      return '<div><b>'+l[i]+'</b><span><i style="left:'+((120+Math.min(v,0))/1.5)+'%;width:'+Math.abs(v)/1.5+'%"></i></span></div>';
    }).join('')+'</div>';
    case 22: return '<div class="matrix">'+pairs(main)+'</div>';
    case 23: return split('<div class="benchmark"><span>1.5×</span><span>2.0×</span><span>4.0×</span></div><p>Current ratio • Two possible benchmarks for a company at 2.0×</p>',list(main));
    case 25: return split(focus('EBIT ÷ interest','Interest coverage'),list(main));
    case 26: return split('<blockquote>'+l[0]+l[1]+'</blockquote>',list(main.slice(2)));
    case 27: return stats(main)+'<p>'+l[6]+'</p>'+vote('conflict','Choose the first area to investigate',['Demand growth','Return on equity','Debt service and leverage']);
    case 29: return list(main)+pic('manager','Outdoor retailer considering the finance team’s brief');
    default: return stats(main);
  }
}
function render(s,i) {
  const {page,id,title,lines,tag,link}=s;
  const tone=[1,4,13,14,18,22,31].includes(page)?'navy':'paper';
  const cue=[7,8,16,17,18,25,29,30].includes(page)?'task':'';
  const caption=link?'<a target="_blank" rel="noopener" href="'+esc(link)+'">'+esc(tag)+' ↗</a>':esc(tag);
  const footer=({1:'',2:'Start with Class Practice. Then compare TechStyle Retail and Urban Goods.',8:'',12:'Sales rose. Which operating costs would you investigate?',13:'',19:'Which firm needs the most physical capital?',27:''})[page]??lines.at(-1);
  const h=page===1?'h1':'h2';
  const exit=page===31?'<div class="exit"><p>Margin and turnover stay fixed. The equity multiplier and ROE rise.</p>'+vote('exit','What changed?',['Operations improved','Financing changed','The driver is unclear'])+'<small>Explain one risk you would investigate.</small></div>':'';
  return `<section id="slide-${i+1}" class="slide ${tone} ${cue} p${page}" data-label="${esc(title)}" data-source-slides="${page}" data-page-id="${id}" data-reference="${s.ref}">
    <div class="tag">${caption}</div><${h}>${esc(title)}</${h}>
    <div class="visual">${layout(page,lines.map(esc))}</div>${exit}
    ${footer?'<footer>'+esc(footer)+'</footer>':''}</section>`;
}
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BUS311 · M04 · Ratio Analysis and Corporate Performance</title>
<link rel="icon" href="data:,">
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&amp;family=Geist:wght@400;500;600;700;800&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap" rel="stylesheet">
<style>${await read('deck.css')}</style></head><body><deck-stage width="1920" height="1080" no-rail>
${slides.map(render).join('\n')}
</deck-stage><script>${deckRuntime({presenter:false})}</script><script>${await read('activities.js')}</script></body></html>`;
await fs.writeFile(new URL('bus311-intro-m04-l01-slides.html', folder), html);
console.log('Built M04 student deck with',slides.length,'slides.');
