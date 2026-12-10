import validation from './bio-validation.json';
export const isPublicBioPath = (path:string) => path === '/bio' || path.startsWith('/bio/');
export const bioThemes = ['minimal-slate','clean-travertine','midnight-neon','sunset-amber','forest-emerald'] as const;
export type PublicBio = {display_name:string;bio:string;theme:string;links:{title:string;short_code:string}[]};
export type BioLinkInput = {title:string;short_code?:string;long_url?:string;active:boolean};
export type BioInput = {handle:string;display_name:string;bio:string;theme:string;published:boolean;delete?:boolean;links:BioLinkInput[]};
export type BioPage = Omit<BioInput,'links'> & {disabled:boolean;views:{date:string;views:number|null}[];links:{title:string;short_code:string;active:boolean;status:string;clicks:number}[]};
export type BioResult = {page:BioPage|null};
export function validBioText(value:string,max:number,min=0):boolean {
 const text=value.normalize('NFC').trim();
 return !/[\p{C}\u034f\ufe00-\ufe0f]/u.test(value)&&[...text].length>=min&&[...text].length<=max&&!/https?\s*:/i.test(text)&&!/[^\s@]+@[^\s@]+\.[^\s@]+/.test(text)&&!/(?:\+?\p{Nd}[\p{Nd}\s().-]{5,}\p{Nd})/u.test(text);
}
export async function fetchPublicBio(handle:string):Promise<PublicBio> {
 const base=process.env.NEXT_PUBLIC_API_URL||'';
 const response=await fetch(`${base}/bio/${encodeURIComponent(handle)}`,{credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(10000)});
 if(!response.ok)throw new Error(response.status===404?'Page not found':response.status===429?'Too many requests. Please retry shortly.':'Page temporarily unavailable.');
 return response.json();
}
export const sampleBio = ():BioPage => ({handle:'sample-profile',display_name:'Sample creator',bio:'A sample page with local data.',theme:'minimal-slate',published:true,disabled:false,views:[],links:[{title:'Sample link',short_code:'sample-bio',active:true,status:'active',clicks:12}]});

export function validBioHandle(value:string):boolean {
 if(!/^[\x00-\x7f]*$/.test(value))return false;
 const normalized=value.trim().toLowerCase();
 return normalized.length>=3&&normalized.length<=30&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(normalized)&&!/^\d+$/.test(normalized)&&!validation.reserved.some(word=>word.replaceAll('-','')===normalized.replaceAll('-',''));
}
