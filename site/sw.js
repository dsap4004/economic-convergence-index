const key='eci-v1.2.1-1'
const files=['./','index.html','style.css','app.js','manifest.webmanifest','192.png','512.png','snapshot.json','history.csv']
self.oninstall=e=>e.waitUntil(caches.open(key).then(c=>c.addAll(files)).then(()=>self.skipWaiting()))
self.onactivate=e=>e.waitUntil(self.clients.claim())
self.onfetch=e=>{
 if(e.request.method!=='GET'||!e.request.url.startsWith(self.registration.scope))return
 e.respondWith((async()=>{
  const cache=await caches.open(key)
  try{
   const response=await fetch(e.request,{cache:'no-store'})
   if(!response.ok)throw Error()
   if(e.request.url.endsWith('snapshot.json')&&!(await response.clone().json()).series)throw Error()
   await cache.put(e.request,response.clone())
   return response
  }catch{return await cache.match(e.request,{ignoreSearch:true})||Response.error()}
 })())
}
