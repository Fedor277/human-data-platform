export function StatusBadge({ value }: { value: string }) {
  const cls = ["ready","succeeded","approved","reviewed"].includes(value) ? "green" : ["failed","rejected"].includes(value) ? "red" : "amber";
  return <span className={`badge ${cls}`}>{value.replaceAll("_"," ")}</span>;
}
