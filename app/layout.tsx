import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Apex Finance | Executive Dashboard",
  description:
    "Enterprise-grade financial analytics dashboard with real-time insights",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <head>
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-surface antialiased">
        {/* Background ambient effects */}
        <div className="fixed inset-0 pointer-events-none">
          <div className="absolute inset-0 bg-hero-glow" />
          <div className="absolute inset-0 bg-hero-glow-2" />
          <div
            className="absolute inset-0 opacity-[0.015]"
            style={{
              backgroundImage: `radial-gradient(circle at 1px 1px, rgba(255,255,255,0.3) 1px, transparent 0)`,
              backgroundSize: "40px 40px",
            }}
          />
        </div>
        <div className="relative z-10">{children}</div>
      </body>
    </html>
  );
}
