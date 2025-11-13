import ErrorPage from "components/errors/errorPage";
import { NextRouter, useRouter } from "next/router";
import { useEffect, useState } from "react";

export default function NotFound() {
  const _router = useRouter();
  const [router, setRouter] = useState<NextRouter>();

  useEffect(() => {
    setRouter(_router);
  }, [_router]);

  if (!router) {
    return null;
  }

  return (
    <ErrorPage
      statusCode={404}
      buttonText="Back to your search"
      errorText="An unexpected break is the perfect opportunity to take a breath"
      onButtonClick={() => router.push("/")}
    />
  );
}
