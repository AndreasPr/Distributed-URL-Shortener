'use client';
import {useEffect,useState} from 'react';
import {fetchPublicBio,type PublicBio as Data} from '../lib/bio';
import {designFont} from '../lib/design-font';
import {Button} from './ui/button';

export function BioRenderer({data,sample=false,preview=false}:{data:Data;sample?:boolean;preview?:boolean}) {
 const Heading=preview?"h3":"h1";
 return <section data-design="v2" data-bio-theme={data.theme} className={`${designFont.variable} bio-page mx-auto w-full ${preview?"max-w-[320px] rounded-[36px] border-4 border-slate-900 dark:border-slate-800 p-4 shadow-2xl":"max-w-lg rounded-xl p-6"}`} aria-label="Bio profile">
  {sample&&<p>Sample — local data only.</p>}
  {preview&&<div aria-hidden="true" className="mx-auto mb-6 h-4 w-24 rounded-full bg-slate-900 dark:bg-black"/>}
  <div aria-hidden="true" className="mx-auto flex size-18 items-center justify-center rounded-full border-2 shadow-md text-2xl">{data.display_name.slice(0,2).toUpperCase()}</div>
  <Heading className={preview?"mt-2 break-words text-center text-sm font-bold tracking-tight":"mt-4 break-words text-center text-3xl font-bold"}>{data.display_name}</Heading>
  <p className="my-4 whitespace-pre-wrap break-words text-center">{data.bio}</p>
  <ul className="space-y-3">{data.links.map(link=><li key={link.short_code}>
   <a className="block min-h-11 rounded-lg border p-3 text-center font-semibold focus-visible:outline focus-visible:outline-2" href={sample?`https://example.invalid/${encodeURIComponent(link.short_code)}`:`/s/${encodeURIComponent(link.short_code)}`} rel="noopener noreferrer nofollow ugc">{link.title}</a>
   {!sample&&<a className="inline-flex min-h-11 items-center underline" href={`/report/${encodeURIComponent(link.short_code)}`}>Report {link.title}</a>}
  </li>)}</ul>
  <p className="mt-6 text-sm">Relaymark does not verify who runs this page. Report a link.</p>
  <a href="/abuse" className="inline-flex min-h-11 items-center underline">Report this page</a>
 </section>;
}
export function PublicBioPage({handle}:{handle:string}) {
 const [data,setData]=useState<Data|null>(null);const [error,setError]=useState('');const [attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;fetchPublicBio(handle).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setError(e instanceof Error?e.message:'Page temporarily unavailable.')});return()=>{active=false}},[handle,attempt]);
 return <main id="main-content" className="mx-auto max-w-2xl p-4">{data?<BioRenderer data={data}/>:error?<><h1>{error}</h1>{error!=='Page not found'&&<Button onClick={()=>{setError('');setAttempt(n=>n+1)}}>Retry</Button>}</>:<p role="status">Loading page…</p>}</main>;
}
