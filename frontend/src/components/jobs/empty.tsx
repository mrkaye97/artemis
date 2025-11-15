import { usePreferencePopoverStore } from "common/zustand/store";
import { Button } from "components/ui/button";
import { Card, CardContent } from "components/ui/card";

type ExplanationProps = {
  headline: string;
  body: string;
  hint: string;
};

function Explanation({ headline, body, hint }: ExplanationProps) {
  return (
    <div className="flex flex-col gap-y-2">
      <p className="artemis-emphasis1">{headline}</p>
      <div className="flex flex-col">
        <p className="artemis-body1">{body}</p>
        <ul>
          <li className="artemis-body1">{hint}</li>
        </ul>
      </div>
    </div>
  );
}

export function PostingEmptyState({ isEmpty = false }: { isEmpty?: boolean }) {
  const { handleOpenChange } = usePreferencePopoverStore();
  return (
    <Card className="flex min-h-28 w-full border border-brand-primary py-10 md:px-8">
      <CardContent className="flex size-full flex-col justify-start gap-y-4 md:px-32">
        <p className="artemis-h6 text-center">
          {isEmpty
            ? "Sorry, no jobs match your preferences."
            : "Hoping for more matches?"}
        </p>
        <p>
          {isEmpty
            ? "Here are some possible reasons why it's happening:"
            : "Here are some possible reasons you're not seeing as many jobs as you hoped for:"}
        </p>
        <Explanation
          headline="You've applied a lot of filters"
          body="We think this is a good thing. You're only seeing jobs that match what YOU want."
          hint="To see more jobs, relax your constraints (for example, change Only Show to Prioritize on your keywords or include remove roles)"
        />
        <Explanation
          headline="There are not many jobs matching what you're looking for."
          body="We have over 10,000 companies in our database, but no control over who's hiring and for what roles."
          hint="To see more jobs, try searching for alternate titles using the free-text title inputs."
        />
        <div className="flex flex-row items-center justify-center">
          <Button
            variant="contained"
            className="max-w-64"
            onClick={() => handleOpenChange(true)}
          >
            Update your preferences
          </Button>
        </div>
        <p className="artemis-h6 pt-4 text-center">
          We have new jobs every day, so check back tomorrow.
        </p>
      </CardContent>
    </Card>
  );
}
