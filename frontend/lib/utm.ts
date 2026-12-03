export const utmKeys = ['utm_source','utm_medium','utm_campaign','utm_term','utm_content'] as const;
export type UTMValues = Partial<Record<typeof utmKeys[number], string>>;
export function buildUTM(base: string, values: UTMValues, replace=false) {
  let url: URL;
  try { url=new URL(base); } catch { throw new Error('Enter a valid HTTP(S) URL.'); }
  if(!['http:','https:'].includes(url.protocol))throw new Error('Use HTTP or HTTPS.');
  const kept:string[]=[];
  for(const key of utmKeys){
    const raw=values[key]||'';
    if(/[\x00-\x1f\x7f-\x9f]/.test(raw)||raw.trim().length>100)throw new Error('UTM values must be at most 100 characters without control characters.');
    const value=raw.trim(); if(!value)continue;
    if(url.searchParams.has(key)&&!replace){kept.push(key);continue;}
    url.searchParams.set(key,value);
  }
  const result=url.href;
  if(result.length>2048)throw new Error('The final URL exceeds 2048 characters.');
  return {url:result,kept};
}
