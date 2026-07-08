import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/lib/query-provider";

export const metadata: Metadata = {
  title: "FinOps Intelligence Agent",
  description: "Agentic FinOps command center for enterprise operations.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
