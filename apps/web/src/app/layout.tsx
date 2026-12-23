import type { ReactNode } from "react";
import Link from "next/link";
import {
  Compass,
  Telescope,
  Layers3,
  Sparkles,
  UserRound,
  Library,
  Columns3,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./styles.css";

export const metadata = {
  title: "BD Copilot",
  description: "Review account evidence and research fit.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header>
          <div className="wrap bar">
            <Link href="/discover" className="brand">
              <span>
                <Compass size={23} />
              </span>
              BD Copilot
            </Link>
            <nav>
              <Link href="/discover" prefetch={false}>
                <Telescope size={17} />
                Discover
              </Link>
              <Link href="/prospects">
                <Layers3 size={17} />
                Prospects
              </Link>
              <Link href="/portfolio">
                <Library size={17} />
                Portfolio
              </Link>
              <Link href="/pipeline">
                <Columns3 size={17} />
                Pipeline
              </Link>
            </nav>
            <div
              className="disabled"
              title="No approved AI provider is connected"
            >
              <Sparkles size={15} />
              Generation disabled
            </div>
            <div className="avatar" title="Local operator">
              <UserRound size={18} />
            </div>
          </div>
        </header>
        <main className="wrap">{children}</main>
      </body>
    </html>
  );
}
