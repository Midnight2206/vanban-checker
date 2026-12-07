import type { Metadata, Viewport } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import Script from "next/script";
import { SiteHeader } from "@/components/site-header";
import { ThemeProvider } from "@/components/theme-provider";
import { themeBootScript } from "@/theme/theme";
import "./globals.css";

const beVietnam = Be_Vietnam_Pro({
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--font-be-vietnam",
});

export const metadata: Metadata = {
  title: "Kiểm tra thể thức",
  description: "Kiểm tra thể thức văn bản .docx theo Nghị định 30/2020/NĐ-CP.",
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

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="vi"
      className={beVietnam.variable}
      data-mode="light"
      data-contrast="normal"
      data-palette="cong-vu"
      suppressHydrationWarning
    >
      <head>
        <meta name="theme-color" content="#D5DEE3" />
      </head>
      <body className={`${beVietnam.className} min-h-screen bg-background text-foreground antialiased`}>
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
