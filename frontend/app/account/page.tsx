"use client";
import { useEffect, useState } from "react";
import { displayName } from "../../lib/auth/display-name";
import { browserAuth, signOut } from "../../lib/auth/browser";
import Link from "next/link";
import { APIError, realClient } from "../../lib/api";
import { designFont } from "../../lib/design-font";
import { useWorkspaceIdentity } from "../../components/WorkspaceIdentity";
import { SettingsNav } from "../../components/SettingsNav";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Dialog, DialogContent, DialogTitle, DialogDescription, DialogTrigger } from "../../components/ui/dialog";
import { AlertTriangle, FileJson, ShieldAlert, Trash2, UserCheck } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../../components/ui/card";

export default function Account() {
  const shared = useWorkspaceIdentity();
  const identity = shared?.identity;
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [message, setMessage] = useState("");
  const [globalOpen, setGlobalOpen] = useState(false);
  const [billingError, setBillingError] = useState("");
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const local = process.env.NEXT_PUBLIC_LOCAL_AUTH === "true";
  useEffect(() => {
    let active = true;
    if (!local) browserAuth().auth.getUser().then(({ data, error }) => {
      if (!active) return;
      if (error) { setMessage("Profile unavailable. Please retry."); return; }
      setName(displayName(data.user?.user_metadata));
      setEmail(data.user?.email || "");
    }).catch(() => { if (active) setMessage("Profile unavailable. Please retry."); });
    return () => { active = false; };
  }, [local]);
  async function exportData() {
    try {
      const data = await realClient.request<unknown>("/me/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const link = document.createElement("a");
      link.href = url; link.download = "relaymark-data.json"; link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMessage("Your export has been downloaded.");
    } catch (error) { setMessage((error as Error).message); }
  }
  async function logout(global: boolean) {
    setBusy(true);
    try {
      if (local) {
        setMessage("LocalAuth is an automatic demo login. Stop the isolated demo to end access.");
        return;
      }
      await signOut(global ? "global" : "local");
      location.assign(new URL("/login", location.origin).href);
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); setGlobalOpen(false); }
  }
  return <main data-design="v2" className={`${designFont.variable} space-y-6`}>
    <SettingsNav />
    <h2 className="text-lg font-bold">Account</h2>
    <p role="status" aria-live="polite">{message || shared?.error}</p>
    <section aria-label="Profile">
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span>Developer Profile Details</span>
          </CardTitle>
          <CardDescription>Manage your display name and check your account details.</CardDescription>
        </CardHeader>
        <CardContent>
      <form className="space-y-4 max-w-xl" onSubmit={async event => {
        event.preventDefault();
        try {
          const { error } = await browserAuth().auth.updateUser({ data: { display_name: name } });
          if (error) throw new Error("Profile update failed.");
          setMessage("Profile saved. Display names never grant permissions.");
        } catch (error) { setMessage((error as Error).message); }
      }}>
            <div className="flex items-center gap-4 pb-2">
              <UserCheck aria-hidden className="w-14 h-14 shrink-0 rounded-full p-3 border border-slate-300 dark:border-white/20" />
              <div className="space-y-0.5 min-w-0 break-all">
                <p className="font-semibold text-xs text-slate-900 dark:text-slate-100">{name}</p>
                <p className="text-[11px] text-muted-foreground font-mono">User ID: {identity?.user_id}</p>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
        <label htmlFor="display-name">Display name</label>
        <Input id="display-name" maxLength={200} value={name} onChange={event => setName(event.target.value)} disabled={local} />
              </div>
              <label>Primary Account Email<Input type="email" value={email} readOnly /></label>
            </div>
      <p className="break-all">{email} · {identity?.role} · {identity ? (identity.email_verified ? "Email verified" : "Email not verified") : (shared?.error ? "Verification status unavailable — cannot reach the API." : "Checking email verification…")}</p>
        <Button disabled={local}>Save profile</Button>
      </form>
        </CardContent>
      </Card>
    </section>
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <FileJson className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            <span>Export Personal Data</span>
          </CardTitle>
          <CardDescription>Download your application data as JSON.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4"><Button onClick={exportData}>Export my data</Button></CardContent>
      </Card>
    <section aria-labelledby="sessions-title" className="rounded-xl border bg-card p-5 space-y-3">
      <h2 id="sessions-title" className="text-xl font-semibold">Sessions</h2>
      <p>Global sign-out revokes refresh sessions. Already issued access tokens can remain valid until expiry.</p>
      <div className="flex flex-wrap gap-3">
        <Button disabled={busy} onClick={() => logout(false)}>Sign out</Button>
        <Dialog open={globalOpen} onOpenChange={open => {if (!busy) setGlobalOpen(open);}}>
          <DialogTrigger asChild><Button variant="outline" disabled={busy}>Sign out everywhere</Button></DialogTrigger>
          <DialogContent data-design="v2" className={designFont.variable}>
            <DialogTitle>Sign out everywhere?</DialogTitle>
            <DialogDescription>Global sign-out revokes refresh sessions. Already issued access tokens can remain valid until expiry.</DialogDescription>
            <div className="flex flex-wrap gap-2"><Button variant="outline" disabled={busy} onClick={() => setGlobalOpen(false)}>Cancel</Button><Button disabled={busy} onClick={() => logout(true)}>{busy ? "Signing out…" : "Confirm sign out everywhere"}</Button></div>
          </DialogContent>
        </Dialog>
      </div>
    </section>
      <div className="p-6 rounded-xl border border-rose-300 dark:border-rose-900/60 bg-rose-50/50 dark:bg-rose-950/20 space-y-4">
        <div>
          <h3 className="font-bold text-base text-rose-950 dark:text-rose-100 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400" />
            <span>Danger Zone: Delete Account</span>
          </h3>
          <p className="text-xs text-rose-800 dark:text-rose-300 mt-1 max-w-2xl">
      Disables your Relaymark account, owned links and keys immediately.
        Your profile and links are purged after 30 days when cleanup runs.
        Transfer ownership first if you are the last owner of a shared workspace. Your Supabase identity is not deleted.</p>
        </div>
        <Dialog open={deleteOpen} onOpenChange={open => {setDeleteOpen(open); setBillingError(""); setConfirmation("");}}>
          <DialogTrigger asChild><Button variant="destructive"><Trash2 />Delete Account</Button></DialogTrigger>
          <DialogContent data-design="v2" className={designFont.variable}>
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-md bg-rose-100 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400 flex items-center justify-center">
                  <ShieldAlert className="w-4 h-4" />
                </div>
                <div>
                  <DialogTitle>Confirm account deletion</DialogTitle>
                  <DialogDescription>This disables your Relaymark account, links and keys immediately.</DialogDescription>
                </div>
              </div>
      {billingError && <p role="alert">{billingError} <Link className="underline" href="/app/settings/billing">Billing and Invoices</Link></p>}
      <label htmlFor="delete-confirmation">Type DELETE to confirm</label>
      <Input id="delete-confirmation" value={confirmation} onChange={event => setConfirmation(event.target.value)} />
      <Button variant="destructive" disabled={confirmation !== "DELETE"} onClick={async () => {
        try {
          await realClient.deleteAccount();
          if (!local) await signOut("global");
          location.assign(new URL("/login", location.origin).href);
        } catch (error) {
          if (error instanceof APIError && error.status === 409 && error.code === "billing_subscription_active") {
            setBillingError(error.message);
            return;
          }
          setDeleteOpen(false); setConfirmation(""); setMessage((error as Error).message);
        }
      }}>Delete account</Button>
          </DialogContent>
        </Dialog>
      </div>
  </main>;
}
