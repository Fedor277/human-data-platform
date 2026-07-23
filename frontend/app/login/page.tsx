"use client";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";

export default function LoginPage() {
  const router=useRouter(); const [email,setEmail]=useState("owner@example.com"); const [password,setPassword]=useState("ChangeMe123!"); const [error,setError]=useState(""); const [busy,setBusy]=useState(false);
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setError("");try{await login(email,password);router.replace("/dashboard");}catch(err){setError(err instanceof Error?err.message:"Login failed");}finally{setBusy(false)}}
  return <div className="login-shell">
    <section className="login-art"><div className="brand"><div className="brand-mark">H</div><div className="brand-copy"><strong>HumanData</strong><span>Operations platform</span></div></div><div><div className="eyebrow">From raw files to trusted training data</div><h1>Build reliable human data at production scale.</h1><p style={{maxWidth:720,fontSize:18}}>Ingest, process, annotate, review, search, measure, and export governed datasets from one secure workspace.</p></div><div className="stat-line"><div><strong>48.7K</strong><span>documents processed</span></div><div><strong>93.6%</strong><span>review approval</span></div><div><strong>1.2M</strong><span>labels managed</span></div></div></section>
    <section className="login-panel"><form className="card login-card" onSubmit={submit}><div className="eyebrow">Secure access</div><h2 style={{fontSize:30,marginTop:8}}>Welcome back</h2><p>Use the seeded demo account or your configured workspace credentials.</p>{error&&<div className="toast" style={{borderColor:"rgba(255,138,138,.35)",color:"#ffc2c2"}}>{error}</div>}<div className="form-grid" style={{marginTop:20}}><div className="field"><label>Email</label><input value={email} onChange={e=>setEmail(e.target.value)} type="email" required/></div><div className="field"><label>Password</label><input value={password} onChange={e=>setPassword(e.target.value)} type="password" required/></div><button className="btn primary" disabled={busy}>{busy?"Signing in…":"Sign in to workspace"}</button></div><p style={{fontSize:11,marginBottom:0}}>Demo: owner@example.com / ChangeMe123!</p></form></section>
  </div>
}
