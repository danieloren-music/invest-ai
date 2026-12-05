import type { Metadata } from "next";
import Script from "next/script";
import { ThemeProvider } from "@/components/ThemeProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Portfolio Pulse AI",
  description: "Personal portfolio intelligence and market signal dashboard"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" suppressHydrationWarning><head><Script src="/theme-init.js" strategy="beforeInteractive" /></head><body><ThemeProvider>{children}</ThemeProvider></body></html>;
}
