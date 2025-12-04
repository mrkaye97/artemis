import { Button } from "components/ui/button";

type StatusCode = 404 | 500;

type ErrorPageProps = {
  statusCode: StatusCode;
  errorText?: string;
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
    <div className="flex min-h-[calc(100vh-56px)] w-full flex-col items-center justify-start px-4 pt-32">
      <div className="flex max-w-md flex-col items-center gap-1 text-center">
        <span className="text-7xl font-semibold leading-none text-brand-600 md:text-8xl">
          {statusCode}
        </span>

        <h1 className="artemis-h3 text-brand-300">
          {statusToMessage(statusCode)}
        </h1>

        {errorText && (
          <p className="artemis-body2 max-w-sm text-brand-500">{errorText}</p>
        )}

        <Button onClick={onButtonClick} className="mt-2">
          {buttonText}
        </Button>
      </div>
    </div>
  );
}
