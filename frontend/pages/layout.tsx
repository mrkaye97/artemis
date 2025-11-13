import Head from "next/head";
import { usePathname } from "next/navigation";

import { ReactNode } from "react";
import { useSearchParams } from "next/navigation";
import { Toaster } from "components/ui/toaster";

export default function Layout({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  const searchParams = useSearchParams();

  const queryParams: Record<string, string> = {};
  searchParams.forEach((value, key) => {
    queryParams[key] = value;
  });

  return (
    pathname && (
      <>
        <Head>
          <meta charSet="utf-8" />
        </Head>
        <Toaster />
        <main>{children}</main>
      </>
    )
  );
}
