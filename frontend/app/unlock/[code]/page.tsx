import {UnlockPage} from '../../../components/UnlockPage';
export const dynamic = 'force-dynamic';
export const metadata = {title:'Unlock link | Relaymark', referrer:'no-referrer'};
export default async function Page({params}:{params:Promise<{code:string}>}) {
  return <UnlockPage code={(await params).code}/>;
}
