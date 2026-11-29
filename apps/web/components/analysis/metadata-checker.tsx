"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { api, type MetadataRow } from "@/lib/api";
import { receiptInput } from "@/lib/images";
import { MetadataRows } from "./metadata-rows";
import { Upload } from "./upload";

const types = { sms: "SMS", email: "Email", image: "Ảnh", chat: "Hội thoại" } as const;
type Kind = keyof typeof types;

export function MetadataChecker() {
  const [kind, setKind] = useState<Kind>("sms");
  return <section className="panel page-panel" id="sieu-du-lieu" aria-labelledby="metadata-heading">
    <h2 id="metadata-heading">Siêu dữ liệu</h2>
    <p className="muted">Đối chiếu thông tin bạn cung cấp. Tín hiệu bất thường cần được kiểm chứng trước khi kết luận lừa đảo.</p>
    <label>Nguồn dữ liệu
      <select value={kind} onChange={event => setKind(event.target.value as Kind)}>
        {Object.entries(types).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
      </select>
    </label>
    <MetadataForm key={kind} kind={kind} />
    <div className="actions">
      <Link href="/website">Xem siêu dữ liệu website</Link>
      <Link href="/qr">Kiểm tra dữ liệu trong QR</Link>
    </div>
  </section>;
}

function MetadataForm({ kind }: { kind: Kind }) {
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<MetadataRow[]>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function check(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    const fields: Record<string, unknown> = Object.fromEntries(
      Array.from(data.entries()).filter((entry): entry is [string, string] => typeof entry[1] === "string" && entry[1].trim() !== ""),
    );
    for (const key of ["messages_5min", "shortest_reply_seconds"]) if (key in fields) fields[key] = Number(fields[key]);
    setRows(undefined);
    setError("");
    setBusy(true);
    try {
      if (kind === "image" && file) {
        fields.image_base64 = await receiptInput(file);
        fields.image_mime = file.type;
      }
      setRows((await api<{ rows: MetadataRow[] }>("/v1/metadata/check", "POST", { kind, ...fields })).rows);
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return <form className="stack" onSubmit={check} onChange={() => setRows(undefined)}>
    {kind === "sms" && <>
      <label>Người gửi hiển thị<input name="sender" maxLength={80} disabled={busy} /></label>
      <label>Thời gian gửi<input name="sent_at" type="datetime-local" disabled={busy} /></label>
      <label>URL trong tin nhắn<input name="url" maxLength={2000} disabled={busy} placeholder="https://example.org/" /></label>
      <label>Tên miền chính thức bạn dùng để đối chiếu<input name="claimed_domain" maxLength={255} disabled={busy} placeholder="momo.vn" /></label>
    </>}
    {kind === "email" && <label>Header email<textarea name="headers" rows={6} maxLength={14000} required disabled={busy}
      placeholder={"From: …\nReply-To: …\nAuthentication-Results: …"} /></label>}
    {kind === "image" && <>
      <Upload file={file} onChange={value => { setFile(value); setRows(undefined); }} disabled={busy} />
      <p className="micro muted">Dùng ảnh gốc PNG hoặc JPEG, tối đa 5 MB. Kết quả chỉ hiển thị định dạng, kích thước và một số trường EXIF.</p>
    </>}
    {kind === "chat" && <>
      <label>Số tin gửi trong 5 phút<input name="messages_5min" type="number" min={1} max={500} disabled={busy} /></label>
      <label>Thời gian phản hồi ngắn nhất (giây)<input name="shortest_reply_seconds" type="number" min={0} max={3600} disabled={busy} /></label>
      <p className="micro muted">Tần suất và thời gian phản hồi giúp xem lại ngữ cảnh gây áp lực.</p>
    </>}
    <div><button className="button primary" disabled={busy || kind === "image" && !file}>{busy ? "Đang đối chiếu…" : "Kiểm tra siêu dữ liệu"}</button></div>
    {error && <p role="alert" className="error">{error}</p>}
    {rows && <div aria-live="polite"><MetadataRows rows={rows} /></div>}
  </form>;
}
