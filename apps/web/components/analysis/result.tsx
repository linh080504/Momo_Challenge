"use client";

import { AlertTriangle, ArrowRight, CircleHelp, Flag, Info, Phone, ShieldCheck, TrendingUp } from "lucide-react";
import { entityLabels, riskLabels, type Analysis, type Session } from "@/lib/api";
import type { AnalyzerKind } from "@/lib/check-draft";
import { ResultActions } from "./result-actions";
import { BrandNotice } from "./brand-notice";
import { ReceiptEvidence } from "./receipt-evidence";
import { WebsiteReportPanel, type WebsiteRefresh } from "./website-report";
import { OrganizationLookup } from "./organization-lookup";

const sources: Record<string, string> = {
  internal_blacklist: "Chiến dịch đã duyệt",
  external_blacklist: "Danh sách cảnh báo cộng đồng",
  domain_check: "Kiểm tra tên miền",
  safe_browsing: "Google Safe Browsing",
  rules: "Dấu hiệu theo quy tắc",
  llm: "Mô hình phân tích",
  vietqr: "Kiểm tra VietQR",
  document: "Phân tích biên lai",
  rdap: "Dữ liệu đăng ký tên miền",
  fraud_url_ml: "Mô hình nhận diện phishing",
  website_content: "Nội dung công khai của trang",
  url_reputation: "Đối chiếu danh sách nguy hiểm",
};

export function Result({ kind, result, initialSession, receipt, websiteImage, websiteRefresh }: {
  kind: AnalyzerKind; result: Analysis; initialSession: Session | null; receipt?: File | null;
  websiteImage?: File | null; websiteRefresh?: WebsiteRefresh;
}) {
  const websiteReport = kind === "website" ? result.website_report : undefined;
  const playbook = result.playbook;
  const contentReview = result.content_review;
  const immediateActions = result.qwen_actions ?? playbook?.actions ?? contentReview?.actions;
  const nextSteps = playbook?.next_steps ?? (playbook?.possible_next ? [playbook.possible_next] : []);
  const orderTaskGuide = result.guidance?.find(item => item.id === "paypause-taxonomy-order-task");
  const hasPublishedDomain = result.url_checks?.some(item => item.brand_source_url);
  const canReportAnonymously = (result.risk_level === "medium" || result.risk_level === "high") &&
    result.evidence.some(item => item.weight > 0);
  const confirmed = result.evidence.some(item => item.source === "internal_blacklist" && item.weight > 0);
  const insufficientEvidence = result.risk_level === "uncertain" && result.risk_score === 0;
  const limitedWebsite = Boolean(websiteReport) && insufficientEvidence;
  const officialBrand = result.url_checks?.length === 1 ? result.url_checks[0].official_brand : null;
  const urlOnly = websiteReport && !websiteReport.screenshot && !websiteReport.markup &&
    !websiteReport.article && websiteReport.public_page?.status !== "read";
  const summary = limitedWebsite && urlOnly ? (officialBrand ?
    `Địa chỉ thuộc tên miền chính thức của ${officialBrand}. Nội dung cụ thể của trang chưa được kiểm tra.` :
    "Chưa thấy tín hiệu rủi ro trong dữ liệu đối chiếu. Nội dung cụ thể của trang chưa được kiểm tra.") :
    kind === "text" && insufficientEvidence && !contentReview && !result.qwen_explanation
      ? "Chưa đủ bằng chứng để xác nhận người gửi hoặc nội dung tin nhắn. Hãy kiểm tra qua kênh chính thức."
      : result.summary;

  const riskTitle = limitedWebsite && urlOnly ? "Cần xác minh nội dung trang" : riskLabels[result.risk_level];
  const banner = websiteReport ? <div className="website-assessment">
    <h2 className={`website-assessment-label risk-${result.risk_level}`}>{riskTitle}</h2>
    <p className="website-assessment-score">Điểm rủi ro <strong className={`risk-${result.risk_level}`}>
      {limitedWebsite ? "Chưa đủ dữ liệu" : `${result.risk_score}/100`}
    </strong></p>
    <p className="muted">{summary}</p>
  </div> : <div className={"result-banner risk-" + result.risk_level}>
        <span className="result-icon">{result.risk_level === "low" ? <ShieldCheck size={26} /> : <AlertTriangle size={26} />}</span>
        <div><h2>{riskTitle}</h2><p>{summary}</p>
          {result.qwen_explanation && <p className="micro">Phân tích của Qwen4-Max</p>}
        </div>
        <div className="result-score" aria-label={`Điểm tín hiệu rủi ro ${result.risk_score} trên 100`}>
          {result.risk_score}<small>/100</small>
          <small className="result-score-label">Điểm tín hiệu rủi ro</small>
        </div>
      </div>;
  return (
    <section className={websiteReport ? "result-panel website-result-panel" : "panel result-panel"} aria-label="Kết quả phân tích">
      {result.brand_alert && <BrandNotice alert={result.brand_alert} />}
      {websiteReport ? <WebsiteReportPanel result={result} image={websiteImage} banner={banner} refresh={websiteRefresh} /> : banner}
      <div className="result-body">
        {result.qwen_explanation && !websiteReport && <p className="micro muted">
          Điểm phản ánh mức đánh giá từ nội dung và dữ liệu đối chiếu. Đây là thang điểm đánh giá, không phải tỷ lệ phần trăm lừa đảo.
        </p>}
        {insufficientEvidence && !websiteReport && !result.qwen_explanation && <p className="micro muted">
          Chưa có tín hiệu được cộng điểm. Nội dung vẫn cần được xác minh.
        </p>}
        {immediateActions || result.risk_level !== "low" ? <section className="result-card playbook-actions">
            <h3><ShieldCheck size={20} aria-hidden="true" /> Việc cần làm ngay</h3>
            {immediateActions ? <ol className="result-numbered">{!result.qwen_actions && playbook?.action_items
              ? playbook.action_items.map(action => <li key={action.title}>
                <div><strong>{action.title}</strong><p>{action.detail}</p></div>
              </li>)
              : immediateActions.map(action => <li key={action}>{action}</li>)}</ol>
              : <p>Tạm dừng chuyển tiền hoặc chia sẻ mã xác thực. Tự mở ứng dụng hoặc gọi qua kênh chính thức để kiểm tra.</p>}
        </section> : null}
        {playbook && <section className="result-card">
          <h3>Phân tích chi tiết thủ đoạn</h3>
          <p className="playbook-title">{playbook.title}</p>
          <p>{playbook.explanation}</p>
          {orderTaskGuide?.source_url && <a className="website-source-link" href={orderTaskGuide.source_url}
            target="_blank" rel="noopener noreferrer">Xem cảnh báo của Trường Cao đẳng Cảnh sát Nhân dân I</a>}
        </section>}
        {confirmed && !result.brand_alert && <p className="notice verified"><ShieldCheck size={20} /> Cảnh báo đã được chuyên viên xác nhận.</p>}
        {result.degraded && !websiteReport && <p className="notice"><Info size={19} /> {result.model === "rules" && result.analysis_path === "deep"
          ? "Chưa có phản hồi từ Qwen4-Max. Kết quả hiện dựa trên quy tắc và dữ liệu đối chiếu."
          : "Một số nguồn đối chiếu hiện chưa có kết quả."}</p>}
        {result.model === "qwen4-max" && !result.qwen_explanation && (!websiteReport || result.image_reader === "qwen4-max") &&
          <p className="muted">Qwen4-Max đã đánh giá các dấu hiệu trích được từ nội dung.</p>}
        {result.image_reader === "qwen4-max" && <p className="muted">Ảnh được đọc bằng Qwen4-Max Vision.</p>}
        {result.image_reader === "local_ocr_fallback" &&
          <p className="notice"><Info size={19} /> Qwen chưa đọc được ảnh. Hệ thống đã dùng OCR cục bộ.</p>}
        {result.document && <ReceiptEvidence evidence={result.document} file={receipt} />}
        {!websiteReport && result.url_checks && <details className="details" open={kind === "text" || undefined}>
          <summary>Kiểm tra tên miền</summary>
          <ul className="evidence">{result.url_checks.map((item, index) => <li key={item.host + index}>
            <strong className="qr-host">{item.host}</strong>
            {item.brand_source_url
              ? <a className="website-source-link" href={item.brand_source_url} target="_blank" rel="noopener noreferrer">
                Xem nguồn công bố của {item.official_brand}
              </a>
              : item.official_brand && <p>Khớp danh mục tên miền chính thức của {item.official_brand}.</p>}
            {item.domain_age_days !== null && <p>Đã đăng ký {item.domain_age_days} ngày trước</p>}
            {item.signals.map(signal => <p key={signal}>{signal}</p>)}
          </li>)}</ul>
        </details>}
        {!!result.content_context?.length && <>
          <h3>{contentReview?.title ?? "Ngữ cảnh của nội dung"}</h3>
          <ul className="flag-list">{result.content_context.map(item =>
            <li key={item.quote + item.reason}><blockquote>“{item.quote}”</blockquote><p>{item.reason}</p></li>)}</ul>
        </>}
        <section className="result-card">
          <h3><AlertTriangle size={19} aria-hidden="true" /> Dấu hiệu phát hiện được</h3>
          {result.red_flags.length ? <ul className="flag-list result-flags">{result.red_flags.map(flag =>
            <li key={flag.quote + flag.reason}><blockquote>“{flag.quote}”</blockquote>
              <p><strong>Vì sao đáng chú ý. </strong>{flag.reason}</p></li>
          )}</ul> : <p className="muted">Chưa ghi nhận câu chữ chứa dấu hiệu rủi ro rõ ràng.</p>}
        </section>
        <section className="result-card result-questions">
          <h3><CircleHelp size={19} aria-hidden="true" /> Câu hỏi tự kiểm chứng</h3>
          <ol className="result-numbered">{result.verification_questions.map(question => <li key={question}>{question}</li>)}</ol>
        </section>
        {playbook && <section className="result-card">
          <h3>Kịch bản phát hiện được</h3>
          <p className="playbook-title">{playbook.title}</p>
          <h4>Đang ở bước {playbook.step}/{playbook.stages.length} theo dấu hiệu hiện có</h4>
          <progress className="playbook-progress" aria-label="Bước khớp với bằng chứng" value={playbook.step} max={playbook.stages.length} />
          {playbook.step_evidence && <p>Chi tiết khớp với bước này là “{playbook.step_evidence}”.</p>}
          <ol className="playbook-stages">
            {playbook.stages.map((stage, index) => <li key={stage}
              aria-current={playbook.step === index + 1 ? "step" : undefined}>
              <span aria-hidden="true">{index + 1}</span>{stage}
            </li>)}
          </ol>
        </section>}
        {nextSteps.length > 0 && <section className="result-card">
          <h3><TrendingUp size={19} aria-hidden="true" /> Có thể xảy ra tiếp theo</h3>
          <ul className="result-followups">{nextSteps.map(step => <li key={step}>
            <ArrowRight size={17} aria-hidden="true" /><span>{step}</span>
          </li>)}</ul>
        </section>}
        {result.guidance?.some(item => item !== orderTaskGuide) && <details className="details" open={hasPublishedDomain || undefined}>
          <summary>Nguồn đối chiếu và hướng dẫn</summary>
          <ul className="question-list">{result.guidance.filter(item => item !== orderTaskGuide).map(item => <li key={item.id}>{item.text}
            {item.source_url && <a className="website-source-link" href={item.source_url} target="_blank"
              rel="noopener noreferrer">Xem hướng dẫn gốc</a>}
          </li>)}</ul>
        </details>}
        {(result.entities.length > 0 || result.evidence.length > 0) &&
          <details className="details">
            <summary>Xem bằng chứng và thông tin đã trích</summary>
            {result.entities.length > 0 && <div className="chips">{result.entities.map((entity, index) =>
              <span className="chip" key={index}>{entityLabels[entity.type] || entity.type} · {entity.display}</span>
            )}</div>}
            <ul className="evidence">{result.evidence.map((item, index) => <li key={item.source + index}>
              <strong>{sources[item.source] || item.source}</strong><p>{item.finding}</p>
            </li>)}</ul>
          </details>}
        <OrganizationLookup key={result.analysis_id} organizations={result.organizations ?? []} />
        <p className="disclaimer">{result.model === "rules"
          ? "Kết quả dựa trên quy tắc và dữ liệu đối chiếu. Hãy xác minh qua kênh chính thức trước khi chuyển tiền."
          : result.ai_disclaimer}</p>
        <section className="result-card result-report-actions">
          <h3><Flag size={19} aria-hidden="true" /> Cảnh báo để bảo vệ người khác</h3>
          <ResultActions key={result.analysis_id} analysisId={result.analysis_id} initialSession={initialSession}
            anonymousReport={canReportAnonymously} />
          {canReportAnonymously && <div className="actions">
            <a className="button secondary" href="tel:156"><Phone size={18} aria-hidden="true" /> Gọi 156 để phản ánh cuộc gọi</a>
            <a className="website-source-link" href="https://xaydungchinhsach.chinhphu.vn/tu-1-11-trien-khai-thi-diem-tong-dai-156-ngan-chan-cuoc-goi-rac-cuoc-goi-co-dau-hieu-lua-dao-119221101101643008.htm"
              target="_blank" rel="noopener noreferrer">Hướng dẫn phản ánh cuộc gọi</a>
          </div>}
        </section>
      </div>
    </section>
  );
}
