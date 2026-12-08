'use client';
import {serviceSnapshot,subscribeService} from '../lib/reliability';
import {PlanLimitHint} from './PlanLimitHint';
import {useEffect,useRef,useState,useSyncExternalStore} from 'react';
import {apiClient} from '../lib/api';
import {parseCSV,writeCSV,csvTemplate,canConfirm,type BulkPreview,type RowResult} from '../lib/csv';
import {buildUTM,type UTMValues} from '../lib/utm';
import {shortLink} from '../lib/short-link';
import {designFont} from '../lib/design-font';
import {useDemoMode} from '../lib/auth/demo-route';
import {UTMFields} from './UTMFields';
import {Button} from './ui/button';
import {Dialog,DialogContent,DialogDescription,DialogTitle} from './ui/dialog';
import {Input} from './ui/input';
function download(text:string,name:string){const url=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
export function ImportLinksDialog({onClose,onCreated,returnFocus}:{onClose:()=>void;onCreated:()=>void;returnFocus:()=>void}){
 const controls=useSyncExternalStore(subscribeService,serviceSnapshot,serviceSnapshot).controls;
 const demo=useDemoMode();const [file,setFile]=useState<ReturnType<typeof parseCSV>|null>(null),[preview,setPreview]=useState<BulkPreview|null>(null),[results,setResults]=useState<RowResult[]|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[paused,setPaused]=useState(false);
 const controlPaused=!demo&&(controls?.read_only_mode===true||controls?.link_creation_enabled===false||controls?.bulk_import_enabled===false);
 const [utm,setUTM]=useState<UTMValues>({}),[replace,setReplace]=useState(false);const flight=useRef(false),generation=useRef(0);
 useEffect(()=>()=>{generation.current++;},[]);
 const rows=file?.rows.map(row=>({...row}))||[];let transformError='';
 if(Object.values(utm).some(Boolean))rows.forEach((row,i)=>{try{row.long_url=buildUTM(row.long_url,utm,replace).url}catch{transformError=`Row ${file?.lines[i]}: invalid UTM result; check URL and length.`;}});
 function close(){generation.current++;setFile(null);setPreview(null);setResults(null);setUTM({});onClose();}
 async function perform(commit:boolean){
  if(flight.current)return;flight.current=true;setBusy(true);setError('');const version=generation.current;
  try{
   const controls=await apiClient.getControls();if(version!==generation.current)return;
   if(controls.read_only_mode||!controls.link_creation_enabled){setPaused(true);setError('Changes are temporarily paused. Existing links remain available.');return;}
   if(controls.bulk_import_enabled===false){setError("Bulk import is temporarily disabled.");return;}
   if(commit){const value=await apiClient.bulkCreate(rows);if(version!==generation.current)return;setResults(value.rows);onCreated();window.dispatchEvent(new Event('links-changed'));}
   else{const value=await apiClient.bulkValidate(rows);if(version!==generation.current)return;setPreview(value);}
  }catch(e){if(version===generation.current)setError(e instanceof Error?e.message:'Import unavailable.');}
  finally{flight.current=false;if(version===generation.current)setBusy(false);}
 }
 return <Dialog open onOpenChange={value=>{if(!value&&!busy)close();}}><DialogContent onCloseAutoFocus={e=>{e.preventDefault();returnFocus();}} data-design="v2" className={`${designFont.className} max-h-[85vh] overflow-y-auto sm:max-w-2xl`}><DialogTitle>Import links from CSV</DialogTitle><DialogDescription>Preview first, then create every row together. Free allowances apply. Files are parsed in memory; rows are sent only when you check or confirm.</DialogDescription>
 {controlPaused&&<p role="status">{controls?.bulk_import_enabled===false?"Bulk import is temporarily disabled.":"Changes are temporarily paused. Existing links remain available."}</p>}
 {!results&&<><Button className="min-h-11" variant="outline" onClick={()=>download(csvTemplate(),'links-template.csv')}>Download template</Button><label>Choose UTF-8 CSV (up to 256 KB)<Input type="file" accept=".csv,text/csv" disabled={busy} onChange={async e=>{const value=e.target.files?.[0];setError('');setPreview(null);setFile(null);if(!value)return;try{if(value.size>256*1024)throw new Error('CSV exceeds 256 KB.');setFile(parseCSV(new Uint8Array(await value.arrayBuffer())));}catch(error){setError(error instanceof Error?error.message:'Invalid CSV.');}}}/></label>
 {file&&<><p>{rows.length} rows. {file.notice}</p><fieldset disabled={busy}><UTMFields values={utm} onChange={v=>{setUTM(v);setPreview(null)}} replace={replace} onReplace={v=>{setReplace(v);setPreview(null)}}/></fieldset><p>Existing UTM values are kept unless Replace is selected.</p>
 <div className="max-w-full overflow-x-auto"><table className="w-full text-sm"><caption>Import preview</caption><thead><tr><th>CSV row</th><th>Destination and metadata</th><th>Validation</th></tr></thead><tbody>{rows.map((row,i)=><tr key={i}><td>{file.lines[i]}</td><td className="max-w-48 break-all"><p>{row.long_url}</p><p>{row.alias}</p><p>{row.title}</p><p>{row.tags?.join("; ")}</p><p>{row.expires_at}</p></td><td>{file.errors.filter(e=>e.row===file.lines[i]).map(e=>e.message).join(' ')||preview?.rows[i]?.error?.message||preview?.rows[i]?.status||'Not checked'}</td></tr>)}</tbody></table></div>
 {transformError&&<p role="alert">{transformError}</p>}
 <Button className="min-h-11" disabled={busy||!!file.errors.length||!!transformError||paused||controlPaused} onClick={()=>void perform(false)}>Check with server</Button>
 {preview&&<><p>Maximum rows: {preview.max_rows}. Remaining today: {preview.remaining_daily}. Workspace spaces: {preview.remaining_workspace}.</p>{!canConfirm(preview,rows.length)&&<p role="alert">Every row must be valid and fit both remaining allowances. Reduce the batch or correct its errors.</p>}<Button className="min-h-11" disabled={busy||paused||controlPaused||!canConfirm(preview,rows.length)||!!transformError} onClick={()=>void perform(true)}>Confirm import</Button></>}
 </>}</>}
 {busy&&<p role="status">{preview?'Creating links…':'Checking rows…'}</p>}{paused&&<p role="status">Changes are temporarily paused. Existing links remain available.</p>}{error&&<div role="alert">{error}<PlanLimitHint message={error}/></div>}
 {results&&<><p role="status">Created {results.length} links{demo?' in this tab only':''}.</p><ul className="break-all">{results.map(row=><li key={row.row}>{demo?`https://demo.invalid/${row.short_code}`:shortLink(row.short_code!)}</li>)}</ul><Button className="min-h-11" onClick={()=>download(writeCSV([['row','status','short_link'],...results.map(row=>[String(row.row),row.status,demo?`https://demo.invalid/${row.short_code}`:shortLink(row.short_code!)])]),'import-results.csv')}>Download results CSV</Button></>}
 <Button className="min-h-11" variant="outline" disabled={busy} onClick={close}>Close import</Button>
 </DialogContent></Dialog>;
}
