export function Icon({ name }: { name: string }) {
  const map: Record<string,string> = { dashboard:"◫", projects:"◆", ingest:"⇧", annotate:"✎", review:"✓", search:"⌕", jobs:"↻", admin:"⚙", data:"▦", export:"⇩" };
  return <span aria-hidden="true">{map[name] ?? "•"}</span>;
}
