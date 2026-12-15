const assert=require('node:assert/strict')
const puppeteer=require('puppeteer')
;(async()=>{
 const browser=await puppeteer.launch({args:['--no-sandbox','--disable-dev-shm-usage']})
 try{
  const page=await browser.newPage()
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(process.argv[2]||'http://127.0.0.1:8310/')
  await page.waitForSelector('#plot svg')
  for(const width of [1440,768,375,320]){
   await page.setViewport({width,height:880})
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
   assert.equal(await page.$$eval('#bars details',nodes=>nodes.length),5)
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width)
   await page.click('#bars summary')
   await page.select('#metric','capture')
   const color=()=>page.$eval('header',el=>getComputedStyle(el).backgroundColor)
   const before=await color()
   await page.click('#theme')
   assert.notEqual(await color(),before)
   assert.equal(await page.$eval('nav span',el=>el.textContent),'TwoWolves Economic Research')
  }
  await page.evaluate(()=>navigator.serviceWorker.ready.then(()=>true))
  await page.waitForFunction(()=>navigator.serviceWorker.controller!==null)
  await page.setOfflineMode(true)
  await page.reload()
  await page.waitForSelector('#plot svg')
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
