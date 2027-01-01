import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {slides} from './decks/bus311-intro-m04-l01-content.mjs';
const dir=new URL('../01-INTRO/M04/',import.meta.url);
const html=await readFile(new URL('bus311-intro-m04-l01-slides.html',dir),'utf8');
const sections=[...html.matchAll(/<section id="slide-(\d+)"[^>]+data-source-slides="(\d+)"[^>]*>(.*?)<\/section>/gs)];
const expected=Array.from({length:31},(_,i)=>i+1).filter(n=>![9,10,28].includes(n));
assert.deepEqual(slides.map(s=>s.page),expected);
assert.deepEqual(sections.map(m=>+m[2]),expected);
assert.equal(new Set(slides.map(s=>s.id)).size,28);
for(const [i,s] of slides.entries()){
  assert.equal(+sections[i][1],i+1);
  assert.ok(sections[i][0].includes(s.id));
  assert.ok(!('note' in s||'notes' in s));
  if(s.link) assert.ok(sections[i][0].includes(s.link));
}
for(const content of [html, JSON.stringify(slides),await readFile(new URL('assets/activities.js',dir),'utf8')]){
  assert.doesNotMatch(content,/speaker-notes|_toggleNotes|instructor only|data-correct|data-reveal|check-choice|correct answer|incorrect|reveal and debrief|class practice reveal|37\.5% ROE/i);
}
for(const name of ['denominator','conflict','exit','dupont']) assert.ok(html.includes('data-interactive="'+name+'"'));
for(const name of ['factors','identity']) assert.ok(html.includes('data-teach="'+name+'"'));
assert.equal(sections[7][3].match(/____/g).length,5);
assert.doesNotMatch(sections[7][3],/40%|60%|50%|1\.50×|2\.00×/);
assert.ok(sections[10][3].includes('10% × 1.5 × (80 ÷ 30) = 40% ROE'));
const multiplier=Number(html.match(/id="leverage-slider"[^>]+value="([^"]+)"/)[1]);
assert.ok(Math.abs(0.1*1.5*multiplier-12000/30000)<1e-12);
assert.ok(Math.abs(0.12*1.5*multiplier-.48)<1e-12);
assert.ok(sections[9][3].includes('10% → 8%') && 45-35===10 && 45.5-37.5===8);
for(const [,src] of html.matchAll(/<img src="([^"]+)"/g)){
  assert.match(src,/^assets\/(outfitter|backpacks|manager)\.png$/);
  await readFile(new URL(src,dir));
}
assert.doesNotMatch(html,/<script[^>]+src=|attachShadow\(|export-download\.canva|media\.canva/);
console.log('M04 student deck passed source, slide, interaction and calculation checks.');
