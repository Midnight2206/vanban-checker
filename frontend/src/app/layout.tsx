import type { Metadata } from "next";
import Script from "next/script";
import { SiteHeader } from "@/components/site-header";
import { ThemeProvider } from "@/components/theme-provider";
import { themeBootScript } from "@/theme/theme";
import "./globals.css";

export const metadata: Metadata = {
  title: "Kiểm tra & Chuẩn hoá Văn bản",
  description: "Phát hiện lỗi thể thức soạn thảo văn bản và tự động chuẩn hoá file .docx theo thông tư hiện hành.",
  icons: {
    icon: [
      { url: "/favicon.ico" },
      { url: "/midnight_favicon_32x32.png", sizes: "32x32", type: "image/png" },
      { url: "/midnight_favicon_16x16.png", sizes: "16x16", type: "image/png" },
    ],
    apple: [{ url: "/midnight_favicon_180x180.png", sizes: "180x180" }],
  },
  manifest: "/site.webmanifest",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="vi"
      data-mode="light"
      data-contrast="normal"
      data-palette="cong-vu"
      suppressHydrationWarning
    >
      <head>
        <meta name="theme-color" content="#1E40AF" />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <Script id="theme-boot" strategy="beforeInteractive">
          {themeBootScript}
        </Script>
        <ThemeProvider>
          <SiteHeader />
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}
