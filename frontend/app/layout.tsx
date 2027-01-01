import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Juniper Table · TableFlow",
  description: "A fictional restaurant and its connected staff workspace. M1 foundation prototype.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">Skip to content</a>
        <header className="site-header">
          <Link className="wordmark" href="/" aria-label="Juniper Table home">
            <span className="brand-mark" aria-hidden="true">J</span>
            Juniper Table<span className="wordmark-dot" aria-hidden="true">.</span>
          </Link>
          <nav aria-label="Main navigation"><Link href="/staff">Staff workspace <span aria-hidden="true">↗</span></Link></nav>
        </header>
        {children}
        <footer className="site-footer">
          <span>Juniper Table <span aria-hidden="true">/</span> A fictional restaurant</span>
          <span>TableFlow · M1 foundation</span>
        </footer>
      </body>
    </html>
  );
}
