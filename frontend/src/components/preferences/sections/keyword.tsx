import { useKeywordPreferences } from "hooks/api/preferences";
import {
  FavoriteExcludeAutocompleteOption,
  NoStatuses,
  PreferenceContainer,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { useMemo, useState } from "react";
import { Search, Heart, EyeOff } from "lucide-react";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { useAuth } from "hooks/auth/auth";

export function KeywordPreferences() {
  const [keyword, setKeyword] = useState("");
  const { createAuthHeader } = useAuth();

  const {
    data: _keywordPreferences,
    isLoading: isKeywordPreferencesLoading,
    createKeywordPreferenceMutation: createMutation,
    deleteKeywordPreferenceMutation: deleteMutation,
  } = useKeywordPreferences();

  const keywordPreferences = useMemo(
    () => _keywordPreferences ?? [],
    [_keywordPreferences],
  );

  const favoriteKeywords = useMemo(
    () =>
      keywordPreferences
        .filter((i) => i.status === "FAVORITED")
        .sort((a, b) =>
          a.keyword.toLowerCase().localeCompare(b.keyword.toLowerCase()),
        ),
    [keywordPreferences],
  );

  const excludedKeywords = useMemo(
    () =>
      keywordPreferences
        .filter((i) => i.status === "EXCLUDED")
        .sort((a, b) =>
          a.keyword.toLowerCase().localeCompare(b.keyword.toLowerCase()),
        ),
    [keywordPreferences],
  );

  const handleAddKeyword = (status: "FAVORITED" | "EXCLUDED") => {
    if (!keyword.trim()) return;

    createMutation.mutate({
      body: {
        keyword: keyword.trim(),
        status,
      },
      headers: createAuthHeader(),
    });

    setKeyword("");
  };

  const isLoading = isKeywordPreferencesLoading;

  if (isLoading) {
    return <></>;
  }

  return (
    <PreferenceContainer sectionTitle="Keywords">
      <div className="h-12 md:w-[440px]">
        <Input
          placeholder="Enter a keyword"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              handleAddKeyword("FAVORITED");
            }
          }}
          startAdornment={
            <div className="pl-3">
              <Search className="size-6" />
            </div>
          }
          endAdornment={
            keyword.trim() && (
              <div className="flex flex-row items-center gap-x-1 pr-2">
                <Button
                  variant="ghost"
                  size="icon"
                  className="size-8"
                  onClick={() => handleAddKeyword("FAVORITED")}
                >
                  <Heart className="size-5" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="size-8"
                  onClick={() => handleAddKeyword("EXCLUDED")}
                >
                  <EyeOff className="size-5" />
                </Button>
              </div>
            )
          }
          className="h-full w-full border-brand-500/50 bg-transparent px-3 py-2.5"
          inputClassName="placeholder:text-white"
        />
      </div>

      <div className="container flex flex-col gap-y-2 p-0">
        <div className="flex flex-row items-center justify-start gap-x-4">
          <p className="my-2">Favorites</p>
        </div>

        {favoriteKeywords.length === 0 ? (
          <NoStatuses status={"FAVORITED"} label="keywords" />
        ) : (
          <ToggleSelectorContainer>
            {favoriteKeywords.map((keywordPreference) => (
              <div
                key={keywordPreference.keyword}
                className="rounded-lg border border-brand-500/30 bg-brand-900/20 px-3 py-2 shadow-sm"
              >
                <FavoriteExcludeAutocompleteOption
                  key={keywordPreference.keyword}
                  show="delete"
                  handleStatusChange={(_status, action) => {
                    if (!_status) {
                      return;
                    }

                    if (action === "create") {
                      // Do nothing
                    } else if (action === "delete") {
                      deleteMutation.mutate({
                        params: {
                          query: {
                            keyword: keywordPreference.keyword,
                          },
                        },
                        headers: createAuthHeader(),
                      });
                    }
                  }}
                  status={"FAVORITED"}
                >
                  <div className="flex flex-row items-center justify-start gap-x-2">
                    <p className="artemis-body1">{keywordPreference.keyword}</p>
                  </div>
                </FavoriteExcludeAutocompleteOption>
              </div>
            ))}
          </ToggleSelectorContainer>
        )}
      </div>
      <div>
        <p className="my-2">Excluded</p>
        {excludedKeywords.length === 0 ? (
          <NoStatuses status={"EXCLUDED"} label="keywords" />
        ) : (
          <ToggleSelectorContainer>
            {excludedKeywords.map((keywordPreference) => (
              <div
                key={keywordPreference.keyword}
                className="rounded-lg border border-neutralGray-700 bg-neutralGray-800/50 px-3 py-2 shadow-sm"
              >
                <FavoriteExcludeAutocompleteOption
                  key={keywordPreference.keyword}
                  show="delete"
                  handleStatusChange={(_status, action) => {
                    if (!_status) {
                      return;
                    }

                    if (action === "create") {
                      // Do nothing
                    } else if (action === "delete") {
                      deleteMutation.mutate({
                        params: {
                          query: {
                            keyword: keywordPreference.keyword,
                          },
                        },
                        headers: createAuthHeader(),
                      });
                    }
                  }}
                  status={"EXCLUDED"}
                >
                  <div className="flex flex-row items-center justify-start gap-x-2">
                    <p className="artemis-body1">{keywordPreference.keyword}</p>
                  </div>
                </FavoriteExcludeAutocompleteOption>
              </div>
            ))}
          </ToggleSelectorContainer>
        )}
      </div>
    </PreferenceContainer>
  );
}
