import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {BioRenderer} from '../../../components/PublicBio';
import type {PublicBio} from '../../../lib/bio';
export const dynamic='force-dynamic';
export const metadata:Metadata={title:'Bio page · Relaymark',robots:{index:false,follow:false,noarchive:true},openGraph:{images:[]},twitter:{images:[]}};
export default async function Page({params}:{params:Promise<{handle:string}>}) {
 const {handle}=await params;
 let response:Response;
 try{
  const origin=new URL(process.env.API_ORIGIN||process.env.NEXT_PUBLIC_API_URL||'');
  if(!['http:','https:'].includes(origin.protocol)||origin.username||origin.password||origin.pathname!=='/'||origin.search||origin.hash)throw new Error('Invalid origin');
  response=await fetch(`${origin.origin}/bio/${encodeURIComponent(handle)}`,{credentials:'omit',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(10000)});
 }catch{return <main id="main-content" className="p-6"><h1>Page temporarily unavailable</h1></main>}
 if(response.status===404)notFound();
 if(!response.ok)return <main id="main-content" className="p-6"><h1>{response.status===429?'Too many requests. Please retry shortly.':'Page temporarily unavailable'}</h1></main>;
 const data=await response.json() as PublicBio;
 return <main id="main-content" className="mx-auto max-w-2xl p-4"><BioRenderer data={data}/></main>;
}
