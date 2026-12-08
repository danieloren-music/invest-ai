import type { Metadata } from "next";
import Script from "next/script";
import { ThemeProvider } from "@/components/ThemeProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Portfolio Pulse",
  description: "Portfolio tracking and market signals",
  icons: { icon: "/icon.svg" }
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" suppressHydrationWarning><head><Script src="/theme-init.js" strategy="beforeInteractive" /></head><body><ThemeProvider>{children}</ThemeProvider></body></html>;
}
