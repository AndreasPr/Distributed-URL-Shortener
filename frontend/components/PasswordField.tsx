'use client';
import {useId, useState} from 'react';
import {Input} from './ui/input';
import {Button} from './ui/button';
export function PasswordField({value,onChange,label,newPassword=false,required=false,disabled=false}:{value:string;onChange:(value:string)=>void;label:string;newPassword?:boolean;required?:boolean;disabled?:boolean}) {
  const id=useId(),[show,setShow]=useState(false);
  return <div className="space-y-2"><label htmlFor={id}>{label}</label><div className="flex gap-2"><Input id={id} className="min-h-11 min-w-0" type={show?'text':'password'} autoComplete={newPassword?'new-password':'off'} value={value} onChange={e=>onChange(e.target.value)} required={required} disabled={disabled} spellCheck={false} autoCapitalize="none"/><Button className="min-h-11" type="button" variant="outline" aria-label={show?'Hide password':'Show password'} aria-pressed={show} onClick={()=>setShow(!show)}>{show?'Hide':'Show'}</Button></div></div>;
}
