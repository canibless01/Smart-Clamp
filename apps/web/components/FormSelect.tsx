"use client";
import {useId,type ReactNode} from 'react';
export default function FormSelect({label,value,onChange,children,disabled=false}:{label:string;value:string;onChange:(value:string)=>void;children:ReactNode;disabled?:boolean}){const id=useId();return <div><label htmlFor={id}>{label}</label><select id={id} className="input" value={value} onChange={e=>onChange(e.target.value)} disabled={disabled}>{children}</select></div>;}
