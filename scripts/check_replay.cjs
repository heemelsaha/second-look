const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const script=fs.readFileSync('docs/replay.html','utf8').split('<script>')[1].split('</script>')[0];
const nodes={},buttons=Array.from({length:3},()=>({setAttribute(k,v){this[k]=v}}));
let tick;
vm.runInNewContext(script,{document:{getElementById:id=>nodes[id]??={},querySelectorAll:()=>buttons},
  setInterval:fn=>{tick=fn;return 1},clearInterval:()=>{tick=null}});
assert.match(nodes.status.textContent,/Gap/);
for(let i=0;i<4;i++){
 nodes.case.onchange({target:{value:i}});
 for(let j=0;j<26;j++){
  nodes.seek.oninput({target:{value:j}});
  assert.equal(nodes.clock.textContent,'+'+(j/25).toFixed(2)+' s');
  assert.equal(nodes.court.innerHTML.match(/<g transform/g).length,10);
  assert(!/NaN|undefined/.test(nodes.bands.innerHTML+nodes.court.innerHTML));
 }
 nodes.play.onclick();for(let k=0;k<25;k++)tick();assert.equal(tick,null);
}
nodes.case.onchange({target:{value:0}});nodes.gap.onclick();assert.equal(nodes.seek.value,8);
buttons.forEach((b,i)=>{b.onclick();assert(nodes.support.textContent.startsWith([18,46,92][i]+' passes'))});
for(const path of ['scripts/efficiency.html','scripts/frame_panel.html'])new vm.Script(fs.readFileSync(path,'utf8').split('<script>')[1].split('</script>')[0]);
console.log('All replay frames, cutoffs, playback and study scripts checked.');
