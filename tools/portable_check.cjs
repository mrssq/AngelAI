/* A portable build test harness. This runs an isolated simulation with no guest switch. */
const {chromium,expect:base}=require('@playwright/test')
const expect=base.configure({timeout:45000})
const fs=require('node:fs')
const path=require('node:path')
const {spawn}=require('node:child_process')
const {randomBytes}=require('node:crypto')
const folder=path.resolve(process.argv[2])
const out=path.resolve('.local/v1/evidence')
const shots=path.join(out,'screens')
fs.mkdirSync(shots,{recursive:true})
fs.mkdirSync(path.resolve('.local/v1/tmp'),{recursive:true})
const state=fs.mkdtempSync(path.resolve('.local/v1/tmp/portable-'))
const exe=path.join(folder,'AngelAI.exe')
const session=randomBytes(32).toString('hex')
const origin='http://127.0.0.1:8473'
const names=['dashboard','assistant','activity-history','reports','server-management','active-directory','users-and-groups','dns-and-dhcp','group-policy','networking','security','certificates','backup','settings','about']
const env={...Object.fromEntries(Object.entries(process.env).filter(([k])=>['WINDIR','SYSTEMROOT','USERPROFILE','SYSTEMDRIVE','COMPUTERNAME','PUBLIC','PROGRAMFILES','PROGRAMDATA','APPDATA','USERNAME','COMMONPROGRAMFILES'].includes(k.toUpperCase()))),
PATH:process.env.SystemRoot+'\\System32;'+process.env.SystemRoot,LOCALAPPDATA:state,TEMP:state,TMP:state,ANGEL_TEST_SESSION:session}
async function run(){
 const evidence={start:new Date().toISOString(),build:'1.0.0',simulated:true,launch:'AngelAI.exe --ui-test --no-browser',developmentPaths:false,cases:[],screens:[],externalRequests:[]}
 const proc=spawn(exe,['--ui-test','--no-browser'],{cwd:state,env,stdio:'ignore',windowsHide:true})
 const headers={authorization:'Bearer '+session,'content-type':'application/json'}
 let browser
 try{
 let ready
 for(let i=0;i<180;i++){
  if(proc.exitCode!==null)throw Error('exe exited '+proc.exitCode)
  try{const r=await fetch(origin+'/api/state',{headers});if(r.ok){ready=await r.json();break}}catch{}
  await new Promise(r=>setTimeout(r,500))
 }
 if(!ready?.simulated||ready.defaultProvider!=='offline'||ready.history.length)throw Error('Fresh offline test state was unavailable')
 evidence.readySeconds=(Date.now()-Date.parse(evidence.start))/1000
 console.log('Ready',evidence.readySeconds,ready.providers.offline)
 browser=await chromium.launch({channel:'chrome',headless:true})
 const ctx=await browser.newContext({viewport:{width:1440,height:1024},deviceScaleFactor:1})
 await ctx.route('**/*',route=>{
 if(route.request().url().startsWith(origin+'/'))return route.continue()
 evidence.externalRequests.push(route.request().resourceType());return route.abort()
 })
 const page=await ctx.newPage()
 page.setDefaultTimeout(240000)
 await page.goto(origin+'/#'+session)
 await expect(page.locator('.picker')).toContainText('Qwen')
 const snap=async file=>{
  await page.mouse.move(0,0)
  await page.evaluate(()=>document.fonts.ready)
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
  const extra=await page.evaluate(()=>Math.max(...['main','nav'].map(s=>{const el=document.querySelector(s);return el.scrollHeight-el.clientHeight})))
  if(extra>0)await page.setViewportSize({width:1440,height:1080+extra})
  await page.screenshot({path:path.join(shots,file+'.png'),animations:'disabled'})
  evidence.screens.push(file)
  await page.setViewportSize({width:1440,height:1024})
 }
 const request=async (text,expected,tag)=>{
   const started=Date.now()
   const res=await fetch(origin+'/api/plans',{method:'POST',headers,body:JSON.stringify({text,conversation:'v1-check',provider:'offline'})})
   const p=await res.json()
   const got=p.steps?.map(x=>x.kind)||p.code
   const entry={text,expected,got,seconds:(Date.now()-started)/1000,correct:JSON.stringify(expected)===JSON.stringify(got)}
   if(tag)entry.correct=entry.correct&&p.steps?.at(-1).args.domain===tag
   evidence.cases.push(entry)
   console.log(text,got,entry.correct,entry.seconds)
   if(p.status==='preview')await fetch(origin+'/api/plans/'+p.id+'/cancel',{method:'POST',headers,body:'{}'})
 }
 await page.locator('textarea').fill('Create DNS zone seminar.test')
 const start=Date.now()
 await page.locator('textarea').press('Enter')
 await page.locator('.pill.preview,[role=alert]').first().waitFor()
 if(await page.locator('[role=alert]').count())throw Error('offline preview failed: '+await page.locator('[role=alert]').innerText())
 evidence.firstPlanSeconds=(Date.now()-start)/1000
 await expect(page.getByText('Approve simulation')).toBeDisabled()
 await snap('16-plan')
 await page.locator('input').fill('SIMULATE')
 const approval=Date.now()
 await page.getByText('Approve simulation').click()
 await expect(page.locator('.pill.simulated')).toBeVisible()
 evidence.approvalSeconds=(Date.now()-approval)/1000
 await page.locator('.step details summary').last().click()
 await snap('17-evidence')
 const final=(await (await fetch(origin+'/api/state',{headers})).json()).history[0]
 if(final.status!=='simulated'||final.provider!=='offline'||!final.simulated)throw Error('unexpected final state')
 fs.writeFileSync(path.join(out,'simulation-report.json'),JSON.stringify(final,null,2))
 await page.getByText('New chat',{exact:true}).click()
 const menu=page.locator('aside nav button,aside footer button')
 for (let i=0;i<names.length;i++){
  const item=menu.nth(i)
  await item.click()
  await expect(page.locator('header strong')).toHaveText(await item.innerText())
  await snap(String(i+1).padStart(2,'0')+'-'+names[i])
 }
 await menu.nth(1).click()
 await page.locator('header').getByRole('button',{name:'العربية'}).click()
 await expect(page.locator('html')).toHaveAttribute('dir','rtl')
 await snap('18-arabic')
 await page.locator('header').getByRole('button',{name:'تغيير المظهر'}).click()
 await snap('19-light-rtl')
 for (const c of [
 ['Please show the installed roles',['inventory']],
 ['اعرض الأدوار',['inventory']],
 ['Install DNS and install IIS',['role','role']],
 ['أنشئ غابة school.test ثم أنشئ وحدة تنظيمية Staff',['role','forest','ou']],
 ['Create DNS zone library.test',['role','zone']],
 ['Add A record books 10.40.3.9',['role','record'],'library.test'],
 ['أضف سجل desk 10.40.3.8',['role','record'],'library.test'],
 ['Check network adapters',['network']],
 ['Create group Librarians',['group']],
 ['أنشئ مستخدم Huda في وحدة تنظيمية Staff',['ou','user']],
 ['Check IIS status',['iis_health']],
 ['Create lab certificate lessons.test',['lab_cert']],
 ['Give group LabTeam read access to folder Handouts',['role','folder','group','folder_read']],
 ])await request(...c)
 evidence.result='completed'
 }finally{
   evidence.end=new Date().toISOString()
   fs.writeFileSync(path.join(out,'portable.json'),JSON.stringify(evidence,null,2))
   if(browser)await browser.close()
   if(proc.exitCode===null && proc.pid){
   const child=require('node:child_process').spawnSync('taskkill.exe',['/PID',String(proc.pid),'/T','/F'],{windowsHide:true})
   if(child.status!==0 && proc.exitCode===null)proc.kill()
   }
 }
}
run().catch(e=>{console.error(e.message.replace(/#[a-f0-9]{64}/gi,'#[omitted]'));process.exitCode=1})
