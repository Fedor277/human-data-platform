export function PageHeader({ eyebrow, title, description, actions }: { eyebrow: string; title: string; description: string; actions?: React.ReactNode }) {
  return <div className="page-header"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p style={{margin:0,maxWidth:760}}>{description}</p></div>{actions && <div className="actions">{actions}</div>}</div>;
}
