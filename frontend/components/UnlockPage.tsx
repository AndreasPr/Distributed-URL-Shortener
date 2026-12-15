'use client';
import Link from 'next/link';
import {useEffect,useState} from 'react';
import {realClient,UnlockError} from '../lib/api';
import {passwordError,unlockDestination} from '../lib/link-password';
import {designFont} from '../lib/design-font';
import {PasswordField} from './PasswordField';
import {Button} from './ui/button';
export function UnlockPage({code}:{code:string}) {
  const [password,setPassword]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState(''),[remaining,setRemaining]=useState(0);
  useEffect(()=>{if(remaining<=0)return;const timer=setTimeout(()=>setRemaining(value=>Math.max(0,value-1)),1000);return()=>clearTimeout(timer)},[remaining]);
  async function submit(event:React.FormEvent) {
    event.preventDefault();if(busy||remaining)return;
    if(passwordError(password)){setMessage(passwordError(password));setPassword('');return}
    setBusy(true);setMessage('');const submitted=password;setPassword('');
    try { const result=await realClient.unlock(code,submitted);window.location.assign(unlockDestination(result.redirect_url)); }
    catch(error) {
      if(error instanceof UnlockError) {
        if(error.status===429){setRemaining(Math.min(900,Math.max(1,Math.ceil(error.retryAfter||30))));setMessage('Too many attempts. Please wait before trying again.')}
        else if(error.status===401)setMessage('Incorrect password. Please try again.');
        else if(error.status===410)setMessage('This link has expired.');
        else if(error.status===451)setMessage(error.code==='review_required'?'This protected link is held for admin review. A password cannot bypass the review.':'This link is blocked. You cannot continue.');
        else if(error.status===404)setMessage('This link is unavailable.');
        else if(error.status===503)setMessage('Unlock is temporarily unavailable. Please try again later.');
        else setMessage('Unable to unlock this link. Check the password length and retry.');
      } else setMessage('Unable to connect or verify the response. Check your connection and retry.');
    } finally {setPassword('');setBusy(false)}
  }
  return <div className={`${designFont.variable} w-full mx-auto max-w-md text-sm space-y-5 px-4 py-12`}><h1 className="text-center text-3xl font-extrabold tracking-tight">Password protected link</h1><p>Enter the password shared by the link owner. The destination is hidden until the password and safety checks pass.</p><form className="space-y-4 panel p-5" onSubmit={submit}><PasswordField value={password} onChange={setPassword} label="Link password" required disabled={busy||remaining>0}/><Button className="min-h-11" disabled={busy||remaining>0}>{busy?'Checking…':'Unlock link'}</Button></form>{message&&<p role="alert">{message}</p>}{remaining>0&&<p role="status">Retry in {remaining} seconds.</p>}<Link className="inline-flex min-h-11 items-center underline" href="/">Go back</Link></div>;
}
