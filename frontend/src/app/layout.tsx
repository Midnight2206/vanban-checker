import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Kiểm tra & Chuẩn hoá Văn bản",
  description: "Phát hiện lỗi thể thức soạn thảo văn bản và tự động chuẩn hoá file .docx theo thông tư hiện hành.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
