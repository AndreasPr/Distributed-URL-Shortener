import {Bot, Code2, CircleHelp, UserRound} from 'lucide-react';
import type {URLEntry} from '../lib/api';
import {originLabel} from '../lib/link-attribution';
import {Badge} from './ui/badge';
export function OriginBadge({link}:{link:Pick<URLEntry,'created_via'|'agent_label'>}) {
  const Icon=link.created_via==='human'?UserRound:link.created_via==='api'?Code2:link.created_via==='agent'?Bot:CircleHelp;
  return <div className="min-w-0 space-y-1"><Badge variant="secondary" className="max-w-full whitespace-normal"><Icon aria-hidden="true" className="size-3 shrink-0"/>{originLabel(link.created_via)}</Badge>{link.created_via==='agent'&&link.agent_label&&<p className="break-all text-xs">{link.agent_label}</p>}</div>;
}
