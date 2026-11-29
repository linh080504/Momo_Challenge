import type { Metadata } from "next";
import { PhoneCall } from "lucide-react";
import { CallGuard } from "@/components/analysis/call-guard";
import { MetadataChecker } from "@/components/analysis/metadata-checker";

export const metadata: Metadata = {
  title: "Kiểm tra cuộc gọi",
  description: "Thử nhận diện cuộc gọi lừa đảo và đối chiếu siêu dữ liệu với PayPause.",
};

export default function CallCheckPage() {
  return <div className="shell page-section stack">
    <header className="website-intro">
      <span className="heading-icon"><PhoneCall size={26} aria-hidden="true" /></span>
      <h1>Kiểm tra cuộc gọi</h1>
      <p>Thử một tình huống hoặc bật micro để nhận cảnh báo khi lời thoại có dấu hiệu lừa đảo.</p>
    </header>
    <CallGuard />
    <MetadataChecker />
  </div>;
}
