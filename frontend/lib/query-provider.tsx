"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { useState } from "react";
import { Toaster } from "sonner";

const DASHBOARD_REFRESH_MS = Number(
  process.env.NEXT_PUBLIC_DASHBOARD_REFRESH_MS ?? 15000,
);

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            refetchInterval: DASHBOARD_REFRESH_MS,
            refetchIntervalInBackground: true,
            refetchOnWindowFocus: false,
            retry: 1,
            staleTime: 0,
          },
        },
      }),
  );

  return (
    <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
      <Toaster richColors position="top-right" />
    </ThemeProvider>
  );
}