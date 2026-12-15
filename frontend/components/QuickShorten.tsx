"use client";

import Link from "next/link";
import {useRef, useState, useSyncExternalStore, type FormEvent} from "react";
import {apiClient, APIError, type AnonymousResult} from "../lib/api";
import {anonymousMessage, serviceSnapshot, showAnonymous, subscribeService} from "../lib/reliability";
import {shortLink} from "../lib/short-link";
import {Turnstile} from "./Turnstile";
import {Button} from "./ui/button";
import {Input} from "./ui/input";

export default function QuickShorten({nonce, sample=false}:{nonce:string;sample?:boolean}) {
  const {controls}=useSyncExternalStore(subscribeService, serviceSnapshot, serviceSnapshot);
  if (!sample && !showAnonymous(controls)) return null;
  return <QuickForm nonce={nonce} sample={sample}/>;
}

function QuickForm({nonce,sample}:{nonce:string;sample:boolean}) {
  const [token,setToken]=useState("");
  const [widget,setWidget]=useState(0);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  const [result,setResult]=useState<AnonymousResult|null>(null);
  const feedback=useRef<HTMLParagraphElement>(null);
  const url=result && (sample ? result.short_url : shortLink(result.short_code));
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || (!sample && !token)) return;
    const form=event.currentTarget;
    const value=String(new FormData(form).get("destination") || "");
    setBusy(true);
    setMessage("Creating quick link…");
    try {
      setResult(await apiClient.anonymousShorten(value,token));
      form.reset();
      setMessage(sample?"Sample only. This link does not redirect.":"Quick link created.");
    } catch(error) {
      setMessage(error instanceof APIError ? error.message : anonymousMessage(0,null));
      setWidget(n=>n+1);
    } finally {
      setToken("");
      setBusy(false);
      feedback.current?.focus();
    }
  }
  async function copy() {
    if (!url) return;
    try {await navigator.clipboard.writeText(url);setMessage("Quick link copied.");}
    catch {setMessage("Copy unavailable. Select the link to copy it.");}
  }
  return <section data-design="v2" aria-labelledby="quick-title" className="my-8 space-y-4 rounded-xl border bg-card p-3 sm:p-6">
    <h2 id="quick-title" className="text-2xl font-semibold">{sample?"Sample quick link":"Create a quick link"}</h2>
    <p>Expires in 7 days. No statistics or editing. Anyone with the link can open it.</p>
    {!result && <form onSubmit={submit} className="space-y-4">
      <label htmlFor="quick-url">Destination URL</label>
      <Input id="quick-url" name="destination" type="url" autoComplete="off" required maxLength={2048} className="min-h-11" placeholder="https://example.org"/>
      {!sample && <Turnstile key={widget} nonce={nonce} onToken={setToken} action="anonymous_shorten"/>}
      <Button className="min-h-11" disabled={busy || (!sample && !token)}>{sample?"Try sample":"Create quick link"}</Button>
    </form>}
    <p tabIndex={-1} ref={feedback} role="status" aria-live="polite">{message}</p>
    {result && url && <div className="space-y-3">
      <p className="break-all select-all">{url}</p>
      <Button type="button" className="min-h-11" onClick={copy}>Copy quick link</Button>
      <p>Expires <time dateTime={result.expires_at}>{new Date(result.expires_at).toLocaleString()}</time></p>
      <Link href="/signup" prefetch={false} className="inline-flex min-h-11 items-center underline">Create a free account to keep and track this link</Link>
      <p>You must create it again in your account. This temporary link cannot be transferred.</p>
    </div>}
  </section>;
}
