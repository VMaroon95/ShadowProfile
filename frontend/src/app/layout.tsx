import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ShadowProfile Elite — Adversarial Privacy Audit",
  description: "See what AI can infer about you from public data",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-gradient-animated min-h-screen antialiased">{children}</body>
    </html>
  );
}
