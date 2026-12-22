'use client';
import { brand, qrInk } from "./Brand";
import { useId, useMemo, useState } from 'react';
import { toast } from 'sonner';
import { buildMatrix, drawPng, qrFilename, renderSvg, validColors, type Correction } from '../lib/qr-code';
import { shortLink } from '../lib/short-link';
import { designFont } from '../lib/design-font';
import { useDemoMode } from '../lib/auth/demo-route';
import { Button } from './ui/button';
import { Dialog, DialogContent, DialogTitle, DialogDescription, DialogTrigger } from './ui/dialog';
export function QrDialog({code,passwordProtected=false,icon}: {icon?: React.ReactNode; code: string; passwordProtected?: boolean}) {
  const [open, setOpen] = useState(false);
  return <Dialog open={open} onOpenChange={setOpen}>
    <DialogTrigger asChild><Button variant={icon?"ghost":"outline"} title={icon?"QR code":undefined} className={icon?"p-1.5 rounded hover:bg-slate-100 dark:hover:bg-white/10 text-muted-foreground hover:text-slate-900 dark:hover:text-white transition-colors":"min-h-11"} aria-label={`QR code for ${code}`}>{icon ?? "QR"}</Button></DialogTrigger>
    {open && <QrContents code={code} passwordProtected={passwordProtected} />}
  </Dialog>;
}
function QrContents({code,passwordProtected=false}: {code: string; passwordProtected?: boolean}) {
  const demo = useDemoMode(), id = useId();
  const url = demo ? `https://demo.invalid/${encodeURIComponent(code)}` : shortLink(code);
  const [foreground, setForeground] = useState(qrInk.Black), [background, setBackground] = useState(brand.white);
  const [level, setLevel] = useState<Correction>('M'), [size, setSize] = useState<256 | 512 | 1024>(512);
  const [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const result = useMemo(() => { try { return {matrix: buildMatrix(url, level), error: ''}; } catch { return {matrix: null, error: 'QR unavailable. Configure a valid HTTP or HTTPS short URL (maximum 2048 characters).'}; } }, [url, level]);
  const colorsOK = validColors(foreground, background);
  async function download(format: 'svg' | 'png') {
    if (!result.matrix || !colorsOK || busy) return;
    setError(''); setBusy(true);
    try {
      let blob: Blob;
      if (format === 'svg') blob = new Blob([renderSvg(result.matrix, foreground, background)], {type: 'image/svg+xml'});
      else {
        const canvas = document.createElement('canvas'); drawPng(canvas, result.matrix, size, foreground, background);
        blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob(value => value ? resolve(value) : reject(new Error('PNG unavailable')), 'image/png'));
      }
      const objectUrl = URL.createObjectURL(blob), anchor = document.createElement('a');
      try { anchor.href = objectUrl; anchor.download = qrFilename(code, format, demo); document.body.appendChild(anchor); anchor.click(); }
      finally { anchor.remove(); setTimeout(() => URL.revokeObjectURL(objectUrl), 1000); }
      toast.success('Download requested. Check your browser downloads.');
    } catch { setError('Download could not start. Allow downloads in your browser and try again.'); }
    finally { setBusy(false); }
  }
  return <DialogContent data-design="v2" className={`${designFont.variable} max-h-[90dvh] overflow-y-auto [&_[data-slot=dialog-close]]:min-h-11 [&_[data-slot=dialog-close]]:min-w-11`}>
    <DialogTitle className="pr-10">Short link QR code</DialogTitle>
    <DialogDescription>This static QR opens the short link. A scan counts like any other click; QR scans are not tracked separately.</DialogDescription>
    {passwordProtected && <p>Scanners will be asked for the link password.</p>}
    {demo && <p className="rounded border p-2 font-medium">Sample QR: this link does not redirect</p>}
    {result.matrix && <svg role="img" aria-label={`QR code for ${url}`} viewBox={`0 0 ${result.matrix.length} ${result.matrix.length}`} className="mx-auto h-44 w-44" shapeRendering="crispEdges">
      <rect width="100%" height="100%" fill={background}/>
      <g fill={foreground}>{result.matrix.flatMap((row,y) => row.map((dark,x) => dark ? <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1"/> : null))}</g>
    </svg>}
    <p className="break-all select-all font-mono text-xs">{url}</p>
    <Button variant="outline" className="min-h-11" onClick={async () => { try { await navigator.clipboard.writeText(url); toast.success('Copied short URL.'); } catch { setError('Copy unavailable. Select the URL to copy it manually.'); } }}>Copy short URL</Button>
    <div className="grid grid-cols-2 gap-3">
      <label htmlFor={`${id}-fg`}>Foreground<input id={`${id}-fg`} className="block min-h-11 w-full" type="color" value={foreground} onChange={e => setForeground(e.target.value)}/></label>
      <label htmlFor={`${id}-bg`}>Background<input id={`${id}-bg`} className="block min-h-11 w-full" type="color" value={background} onChange={e => setBackground(e.target.value)}/></label>
    </div>
    <Button className="min-h-11" variant="outline" onClick={() => { setForeground(qrInk.Black);setBackground(brand.white); }}>Reset colors</Button>
    <label htmlFor={`${id}-ecc`}>Error correction<select id={`${id}-ecc`} className="block min-h-11 w-full rounded border bg-background px-2" value={level} onChange={e => setLevel(e.target.value as Correction)}>{['L','M','Q','H'].map(value => <option key={value}>{value}</option>)}</select></label>
    <label htmlFor={`${id}-size`}>PNG size<select id={`${id}-size`} className="block min-h-11 w-full rounded border bg-background px-2" value={size} onChange={e => setSize(Number(e.target.value) as 256 | 512 | 1024)}>{[256,512,1024].map(value => <option key={value} value={value}>{value} px</option>)}</select></label>
    {!colorsOK && <p role="alert">Use a foreground darker than the background with at least 4:1 contrast. Inverted or low-contrast QR codes may not scan.</p>}
    {(result.error || error) && <p role="alert">{result.error || error}</p>}
    <div className="flex flex-wrap gap-2">{(['svg','png'] as const).map(format => <Button key={format} className="min-h-11" disabled={!result.matrix || !colorsOK || busy} onClick={() => download(format)}>Download {format.toUpperCase()}</Button>)}</div>
    <p className="text-xs">If no file appears, check whether your browser blocked the download. The quiet zone is fixed at four modules.</p>
  </DialogContent>;
}
