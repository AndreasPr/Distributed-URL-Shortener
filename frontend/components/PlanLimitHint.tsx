import Link from 'next/link';
export function PlanLimitHint({message}:{message:string|null}) {
 return message?.startsWith('Plan limit reached (') ? <Link className="block underline" href="/settings#usage">View workspace usage</Link> : null;
}
