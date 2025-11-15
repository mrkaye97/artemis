import { Button } from "components/ui/button";

type StatusCode = 404 | 500;

type ErrorPageProps = {
  statusCode: StatusCode;
  errorText: string;
  buttonText: string;
  onButtonClick: () => void;
};

function statusToMessage(statusCode: StatusCode) {
  switch (statusCode) {
    case 404:
      return "Looks like that page doesn't exist";
    case 500:
      return "Something's wrong on our end";
    default:
      return "Something's wrong on our end";
  }
}

export default function ErrorPage({
  statusCode,
  buttonText,
  errorText,
  onButtonClick,
}: ErrorPageProps) {
  return (
    <div className="flex h-dvh w-full flex-col items-center justify-between">
      <div className="min-h-48 w-full bg-desktop-landing-background-top pb-12 md:min-h-72 md:pb-48" />
      <div className="flex size-full flex-col items-center justify-center gap-y-6">
        <p className="text-2xl font-semibold text-brand-primary md:text-5xl">
          {statusToMessage(statusCode)}
        </p>
        <p className="artemis-h4 text-center text-black">{errorText}</p>
        <Button onClick={onButtonClick} className="mt-2">
          {buttonText}
        </Button>
      </div>
      <div className="min-h-48 w-full bg-desktop-landing-background-bottom pt-12 md:min-h-72 md:pt-48" />
    </div>
  );
}
