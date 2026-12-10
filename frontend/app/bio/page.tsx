import {notFound} from 'next/navigation';
import type {Metadata} from 'next';
export const metadata:Metadata={robots:{index:false,follow:false,noarchive:true},openGraph:{images:[]},twitter:{images:[]}};
export default function Page(){notFound()}
