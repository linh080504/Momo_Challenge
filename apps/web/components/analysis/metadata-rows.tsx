import type { MetadataRow } from "@/lib/api";

export function MetadataRows({ rows }: { rows: MetadataRow[] }) {
  return <dl className="metadata-rows">
    {rows.map(row => <div key={row.label}>
      <dt>{row.label}</dt>
      <dd>
        <strong>{row.value}</strong>
        {row.status === "signal" && <span className="badge risk-medium">Tín hiệu cần đối chiếu</span>}
        {row.status === "unverified" && <span className="badge risk-uncertain">Chưa xác minh</span>}
        {row.detail && <p className="micro muted">{row.detail}</p>}
      </dd>
    </div>)}
  </dl>;
}
