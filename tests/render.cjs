const {JSDOM}=require('jsdom'),assert=require('node:assert/strict')
const dom=new JSDOM(require('fs').readFileSync('ECI.html','utf8'),{url:'https://localhost/',runScripts:'dangerously',beforeParse(w){w.matchMedia=()=>({matches:false});w.URL.createObjectURL=()=>''}})
const doc=dom.window.document
assert.equal(doc.querySelectorAll('#bars summary').length,5)
assert(doc.querySelectorAll('#bars .empty').length>=1);assert.equal(doc.querySelectorAll('.interval').length,2)
assert(doc.querySelector('#plot svg'))
doc.querySelector('#theme').click()
assert(doc.documentElement.classList.contains('dark'))
for(const opt of doc.querySelectorAll('#metric option')){
 doc.querySelector('#metric').value=opt.value
 doc.querySelector('#metric').onchange()
 assert(!doc.querySelector('#plot').innerHTML.includes('NaN'))
}
console.log('Snapshot rendered and chart controls passed')
