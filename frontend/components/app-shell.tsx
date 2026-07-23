"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearSession, getSession } from "@/lib/api";
import { Icon } from "./icons";

const nav = [
  ["dashboard","Overview","/dashboard"], ["projects","Projects","/projects"], ["data","Datasets","/datasets"],
  ["ingest","Ingestion","/ingestion"], ["annotate","Annotate","/annotate"], ["review","Review","/review"],
  ["search","Search","/search"], ["jobs","Processing jobs","/jobs"], ["admin","Administration","/admin"],
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname(); const router = useRouter();
  const [name,setName] = useState("Demo Owner"); const [workspace,setWorkspace] = useState("Acme Human Data");
  useEffect(() => { const session=getSession(); if (!session) { router.replace("/login"); return; } setName(session.user.full_name); setWorkspace(session.workspace?.name ?? "Workspace"); },[router]);
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">H</div><div className="brand-copy"><strong>HumanData</strong><span>Operations platform</span></div></div>
      <div className="nav-label">Workspace</div>
      <nav>{nav.map(([icon,label,href]) => <Link className={`nav-link ${pathname===href?"active":""}`} href={href} key={href}><span className="nav-icon"><Icon name={icon}/></span><span>{label}</span></Link>)}</nav>
      <div className="sidebar-footer"><strong style={{fontSize:13}}>{workspace}</strong><small>Production workspace</small></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="search-box"><span>⌕</span><input placeholder="Search documents, datasets, jobs…" onKeyDown={(e)=>{if(e.key==="Enter" && e.currentTarget.value) router.push(`/search?q=${encodeURIComponent(e.currentTarget.value)}`)}} /></div>
      <div className="user-pill"><div><strong style={{fontSize:13}}>{name}</strong><div className="muted" style={{fontSize:11,textAlign:"right"}}>Owner</div></div><button className="avatar" title="Sign out" onClick={()=>{clearSession();router.replace("/login")}}>{name.slice(0,1)}</button></div></header>
      {children}
    </main>
  </div>;
}
