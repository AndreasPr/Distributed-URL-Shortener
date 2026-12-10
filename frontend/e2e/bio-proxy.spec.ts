import {test,expect} from '@playwright/test';
import {spawn,type ChildProcess} from 'node:child_process';
import {createServer} from 'node:net';
import {existsSync} from 'node:fs';

test.describe.configure({mode:'serial'});
async function stop(child:ChildProcess){if(child.exitCode!==null)return;const closed=new Promise<void>(resolve=>child.once('exit',()=>resolve()));child.kill('SIGTERM');await closed;}
async function next(origin:string,certificate?:string){
 const listener=createServer();await new Promise<void>(resolve=>listener.listen(0,'127.0.0.1',resolve));const port=(listener.address() as {port:number}).port;await new Promise<void>(resolve=>listener.close(()=>resolve()));
 const child=spawn(process.execPath,['node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port',String(port)],{env:{...process.env,API_ORIGIN:origin,...(certificate?{NODE_EXTRA_CA_CERTS:certificate}:{})},stdio:['ignore','pipe','pipe']});
 let logs='';child.stdout?.on('data',d=>logs+=String(d));child.stderr?.on('data',d=>logs+=String(d));
 const base=`http://127.0.0.1:${port}`;
 try{for(let i=0;i<100;i++){if(child.exitCode!==null)throw new Error('Fixture Next exited: '+logs);try{await fetch(base+'/bio');return {child,base}}catch{await new Promise(r=>setTimeout(r,100))}}throw new Error('Fixture Next startup timed out: '+logs)}catch(e){await stop(child);throw e}
}
test('production /s proxy forwards HTTPS 307 and unchanged HTML 404',async({request})=>{
 test.setTimeout(60000);
 const tls=spawn('../.venv/bin/python',['e2e/https_fixture.py'],{stdio:['ignore','pipe','pipe']});
 let server:Awaited<ReturnType<typeof next>>|undefined;let certificate='';
 try{
  const config=await new Promise<{origin:string;certificate:string}>((resolve,reject)=>{
    let data='';
    const timer=setTimeout(()=>reject(new Error('TLS fixture startup timed out')),10000);
    tls.once('exit',code=>{clearTimeout(timer);reject(new Error(`TLS fixture exited ${code}`))});
    tls.stdout?.on('data',chunk=>{
      data+=String(chunk);
      if(data.includes('\n')){
        clearTimeout(timer);
        try{resolve(JSON.parse(data.split('\n')[0]))}
        catch{reject(new Error('Invalid fixture startup response'))}
      }
    });
  });
  certificate=config.certificate;server=await next(config.origin,certificate);
  const redirect=await request.get(server.base+'/s/bio-code',{maxRedirects:0});expect(redirect.status()).toBe(307);expect(redirect.headers().location).toBe('https://example.invalid/bio-destination');expect(redirect.headers()['set-cookie']).toBeUndefined();
  const missing=await request.get(server.base+'/s/missing-code',{headers:{Accept:'text/html'},maxRedirects:0});expect(missing.status()).toBe(404);expect(await missing.text()).toContain('Link not found');
 }finally{if(server)await stop(server.child);await stop(tls);if(certificate)expect(existsSync(certificate)).toBe(false)}
});
test('production proxy still refuses plain HTTP API_ORIGIN',async({request})=>{
 test.setTimeout(60000);const server=await next('http://127.0.0.1:3199');
 try{const result=await request.get(server.base+'/s/bio-code',{maxRedirects:0});expect(result.status()).toBe(503)}finally{await stop(server.child)}
});
