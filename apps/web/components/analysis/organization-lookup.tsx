"use client";

import { useId, useState } from "react";
import { MapPin, ExternalLink } from "lucide-react";
import type { Organization } from "@/lib/api";

const mapsKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_EMBED_KEY;

export function OrganizationLookup({ organizations }: { organizations: Organization[] }) {
  const id = useId();
  const [name, setName] = useState(organizations[0]?.name ?? "");
  const [mapQuery, setMapQuery] = useState("");
  const query = name.trim();
  const searchUrl = query && "https://www.google.com/maps/search/?" + new URLSearchParams({ api: "1", query });
  const embedUrl = mapsKey && mapQuery && "https://www.google.com/maps/embed/v1/search?" +
    new URLSearchParams({ key: mapsKey, q: mapQuery });

  return <section className="organization-lookup">
    <h3><MapPin size={19} aria-hidden="true" /> Tra cứu địa điểm cơ quan, doanh nghiệp</h3>
    <p className="muted">Đối chiếu địa chỉ với website chính thức của tổ chức trước khi liên hệ.</p>
    <form className="organization-search" onSubmit={event => {
      event.preventDefault();
      if (mapsKey && query) setMapQuery(query);
    }}>
      <label htmlFor={id}>Tên tổ chức hoặc chi nhánh cần tìm</label>
      <input id={id} value={name} maxLength={120} placeholder="Ví dụ: Vietcombank Hà Nội"
        list={organizations.length > 1 ? id + "-options" : undefined}
        onChange={event => setName(event.target.value)} />
      {organizations.length > 1 && <datalist id={id + "-options"}>
        {organizations.map(organization => <option key={organization.website} value={organization.name} />)}
      </datalist>}
      <div className="actions">
        {mapsKey && <button className="button secondary" disabled={!query}>Hiện bản đồ</button>}
        {searchUrl && <a className="button secondary" href={searchUrl} target="_blank" rel="noopener noreferrer">
          <ExternalLink size={16} aria-hidden="true" /> Mở Google Maps
        </a>}
      </div>
    </form>
    {embedUrl && <iframe className="organization-map" src={embedUrl} title={"Bản đồ tìm " + mapQuery}
      loading="lazy" referrerPolicy="strict-origin-when-cross-origin" />}
    {!!organizations.length && <ul className="question-list">
      {organizations.map(organization => <li key={organization.website}>
        <a href={organization.website} target="_blank" rel="noopener noreferrer">Website chính thức của {organization.name}</a>
      </li>)}
    </ul>}
  </section>;
}
