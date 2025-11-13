import ErrorPage from "components/errors/errorPage";
import { NextRouter, useRouter } from "next/router";
import { useEffect, useState } from "react";

export default function Custom500() {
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
      statusCode={500}
      buttonText="Back to your search"
      errorText="An unexpected break is a great opportunity to remember how awesome you are"
      onButtonClick={() => router.reload()}
    />
  );
}
