import {validatePatch} from './link-management';
export type BulkRow = {long_url:string;alias?:string;title?:string;tags?:string[];expires_at?:string};
export type RowResult = {row:number;status:'valid'|'invalid'|'created';short_code?:string;error?:{code:string;message:string}};
export type BulkPreview = {max_rows:number;remaining_daily:number;remaining_workspace:number;rows:RowResult[]};
const columns=['long_url','alias','title','tags','expires_at'];
export function writeCSV(rows: string[][]): string {
  return rows.map(row=>row.map(cell=>'"'+(/^[=+\-@\t\r]/.test(cell)?"'"+cell:cell).replace(/"/g,'""')+'"').join(',')).join('\r\n')+'\r\n';
}
export const csvTemplate=()=>writeCSV([columns,['https://example.com/article','','Article','news;launch','']]);
export function parseCSV(bytes: Uint8Array,maxRows=100) {
  if(bytes.byteLength>256*1024)throw new Error('CSV exceeds 256 KB.');
  let text:string;
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes).replace(/^\uFEFF/,'');}catch{throw new Error('CSV must be valid UTF-8.');}
  if(/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(text))throw new Error('Binary files are not supported.');
  const records:{cells:string[];line:number}[]=[];
  let cells:string[]=[],field='',quoted=false,closed=false,line=1,start=1;
  function finish(){cells.push(field);if(cells.some(c=>c.trim()))records.push({cells,line:start});cells=[];field='';closed=false;}
  for(let i=0;i<text.length;i++){
    const c=text[i];
    if(quoted){if(c==='"'){if(text[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}else{field+=c;if(c==='\n')line++;}continue;}
    if(c==='"'){if(field||closed)throw new Error(`Row ${line}: unexpected quote.`);quoted=true;}
    else if(c===','){cells.push(field);field='';closed=false;}
    else if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;finish();line++;start=line;}
    else{if(closed)throw new Error(`Row ${line}: text after closing quote.`);field+=c;}
  }
  if(quoted)throw new Error(`Row ${start}: unclosed quote.`);
  if(field||cells.length||closed)finish();
  const header=records.shift()?.cells.map(c=>c.trim().toLowerCase())||[];
  if(!header.includes('long_url'))throw new Error('Missing long_url header.');
  if(new Set(header).size!==header.length)throw new Error('Duplicate CSV header.');
  if(!records.length||records.length>maxRows)throw new Error(`Use 1–${maxRows} data rows; nothing was truncated.`);
  const errors:{row:number;message:string}[]=[];
  const rows=records.map(record=>{
    if(record.cells.length!==header.length)errors.push({row:record.line,message:'Column count does not match header.'});
    const value:Record<string,string>={};header.forEach((key,i)=>{if(columns.includes(key))value[key]=record.cells[i]||'';});
    if(!value.long_url)errors.push({row:record.line,message:'long_url is required.'});
    if(value.expires_at&&!/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(value.expires_at))errors.push({row:record.line,message:'Expiry requires ISO 8601 with timezone.'});
    if(value.long_url)try{const url=new URL(value.long_url);if(!['http:','https:'].includes(url.protocol)||url.username||url.password||value.long_url.length>2048||/[\x00-\x20\x7f\\]/.test(value.long_url))throw new Error();}catch{errors.push({row:record.line,message:'Use a valid HTTP(S) URL without credentials, at most 2048 characters.'});}
    if(value.alias&&!/^[A-Za-z0-9_-]{3,32}$/.test(value.alias))errors.push({row:record.line,message:'Alias must contain 3–32 letters, digits, hyphens or underscores.'});
    for(const field of ['title','tags','expires_at'] as const){
      if(!value[field])continue;
      try{validatePatch({[field]:field==='tags'?value[field].split(';'):value[field]});}catch{errors.push({row:record.line,message:`Invalid ${field}.`});}
    }
    return {long_url:value.long_url,...(value.alias?{alias:value.alias}:{}),...(value.title?{title:value.title}:{}),...(value.tags?{tags:value.tags.split(';')}:{}),...(value.expires_at?{expires_at:value.expires_at}:{})};
  });
  return {rows,lines:records.map(r=>r.line),errors,notice:header.some(c=>!columns.includes(c))?'Unknown columns ignored.':''};
}
export function canConfirm(preview:BulkPreview|null,count:number){return !!preview&&count>0&&preview.rows.length===count&&preview.rows.every(r=>r.status==='valid')&&count<=Math.min(preview.max_rows,preview.remaining_daily,preview.remaining_workspace);}
