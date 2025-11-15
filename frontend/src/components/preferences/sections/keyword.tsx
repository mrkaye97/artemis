import {
  useKeywordPreferences,
  UserPreferenceStatusEnum,
} from "hooks/api/preferences";
import {
  FavoriteExcludeAutocompleteOption,
  NoStatuses,
  PreferenceContainer,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { Popover, PopoverContent, PopoverTrigger } from "components/ui/popover";
import { useMemo, useState } from "react";
import { HeroIconOption, HeroIcon } from "components/base/icons";
import { useDebounce } from "@uidotdev/usehooks";
import { Button } from "components/ui/button";
import {
  Command,
  CommandGroup,
  CommandInput,
  CommandList,
} from "components/ui/command";
import { CommandLoading } from "cmdk";
import { Separator } from "components/ui/separator";
import { useAuth } from "hooks/auth/auth";

type KeywordPreference = {
  keyword: string;
  status: UserPreferenceStatusEnum | null;
  isFreeText: boolean;
};

const initialKeywords: KeywordPreference[] = [
  "A/B Testing",
  "ActiveMQ",
  "Adobe XD",
  "Agile",
  "Airflow",
  "AlienVault",
  "Alteryx",
  "Android",
  "Angular",
  "Ansible",
  "Athena",
  "Assembly",
  "Asana",
  "ASP.NET",
  "AutoCAD",
  "Avro",
  "AWS",
  "Azure",
  "Babel",
  "Big Data",
  "BigQuery",
  "Blockchain",
  "Blender",
  "Bootstrap",
  "Brand Management",
  "Bulma",
  "CATIA",
  "C++",
  "C#",
  "Canvas",
  "Cassandra",
  "Chef",
  "Chakra UI",
  "CI/CD",
  "CircleCI",
  "Cisco",
  "CloudFormation",
  "Cloud Security",
  "Compliance",
  "Confluence",
  "Content Marketing",
  "CRM",
  "CrowdStrike",
  "CSS",
  "Cryptography",
  "Cybersecurity",
  "D3.js",
  "Django",
  "Docker",
  "DynamoDB",
  "Elastic",
  "ElasticSearch",
  "Email Marketing",
  "Encryption",
  "Endpoint Security",
  "Ethereum",
  "Ethical Hacking",
  "Excel",
  "Figma",
  "Flask",
  "Flink",
  "Fortinet",
  "Fortran",
  "Foundation",
  "Fusion 360",
  "Game Design",
  "Game Testing",
  "GDPR",
  "GCP",
  "Git",
  "Go",
  "Google Analytics",
  "Google Data Studio",
  "Google Sheets",
  "GraphQL",
  "Greenplum",
  "Grafana",
  "Graphic Design",
  "Hadoop",
  "Highcharts",
  "HubSpot",
  "HBase",
  "HTML",
  "IaaS",
  "Impala",
  "Incident Response",
  "Integration Testing",
  "IoT",
  "iOS",
  "ISO 27001",
  "JIRA",
  "Java",
  "Jenkins",
  "Jupyter Notebooks",
  "JSX",
  "JSON",
  "Julia",
  "Kafka",
  "Kafka Streams",
  "Kali Linux",
  "Kanban",
  "Kibana",
  "Knime",
  "Kubernetes",
  "Laravel",
  "Linux",
  "Load Testing",
  "Logstash",
  "Looker",
  "Lua",
  "Luigi",
  "Machine Learning",
  "MATLAB",
  "Material-UI",
  "Matplotlib",
  "Maya",
  "McAfee",
  "Memcached",
  "Metabase",
  "Metasploit",
  "Microservices",
  "MicroStrategy",
  "MongoDB",
  "MySQL",
  "Nagios",
  "Nessus",
  "Network Security",
  "Neo4j",
  "New Relic",
  "Node.js",
  "NoSQL",
  "Notion",
  "NumPy",
  "OAuth",
  "Objective-C",
  "OpenAPI",
  "OpenVAS",
  "Oracle",
  "OWASP",
  "Pandas",
  "Pascal",
  "PaaS",
  "Parrot OS",
  "Penetration Testing",
  "Perl",
  "PHP",
  "Phoenix",
  "Pig",
  "Plotly",
  "Presto",
  "Product Management",
  "Prototyping",
  "Proxy",
  "Puppet",
  "Python",
  "QA Testing",
  "Quality Assurance",
  "R",
  "RabbitMQ",
  "Rapid7",
  "React",
  "React Native",
  "Redshift",
  "Redis",
  "Redux",
  "Red Team",
  "REST",
  "RESTful APIs",
  "RPA",
  "Ruby on Rails",
  "Rust",
  "SaaS",
  "Salesforce",
  "SAS",
  "Scala",
  "Scikit-Learn",
  "Scrum",
  "Seaborn",
  "Security Testing",
  "SEO",
  "Shell Scripting",
  "Sketch",
  "Slack",
  "Smart Contracts",
  "Solidity",
  "SolidWorks",
  "Spark",
  "Splunk",
  "Spring Boot",
  "SQL",
  "SSO",
  "SSL/TLS",
  "Stata",
  "Stress Testing",
  "Styled Components",
  "Substance Painter",
  "Superset",
  "Swift",
  "Symfony",
  "Tableau",
  "Tailwind CSS",
  "Tails",
  "Technical Support",
  "TensorFlow",
  "Test Automation",
  "Thrift",
  "Three.js",
  "Trello",
  "Trend Micro",
  "TypeScript",
  "UI Design",
  "Unity",
  "Unity3D",
  "Unreal Engine",
  "User Research",
  "VBA",
  "VHDL",
  "Vulnerability Management",
  "Vue.js",
  "Vuetify",
  "VPN",
  "WAF",
  "WebGL",
  "Webpack",
  "Wireshark",
  "Wireframing",
  "WordPress",
  "XML",
  "Xamarin",
  "XSS",
  "YAML",
  "ZeroMQ",
  "Zero Trust",
  "Zscaler",
  "ZBrush",
  "Zabbix",
  "ZAP",
].map((k) => ({
  keyword: k,
  status: null,
  isFreeText: false,
}));

function KeywordPreferenceAutocompleteOption({
  keyword,
  status,
  isFreeText,
}: KeywordPreference) {
  const { createAuthHeader } = useAuth();

  const {
    createKeywordPreferenceMutation: createMutation,
    deleteKeywordPreferenceMutation: deleteMutation,
  } = useKeywordPreferences();

  return (
    <FavoriteExcludeAutocompleteOption
      show="icons"
      handleStatusChange={(_status, action) => {
        if (!_status) {
          return;
        }

        if (action === "create") {
          createMutation.mutate({
            body: {
              keyword,
              status: _status,
            },
            headers: createAuthHeader(),
          });
        } else if (action === "delete" && status) {
          deleteMutation.mutate({
            params: {
              query: {
                keyword,
              },
            },
            headers: createAuthHeader(),
          });
        }
      }}
      status={status}
    >
      <div className="flex flex-row items-center justify-start gap-x-2">
        {isFreeText && !status ? "Add " + keyword : keyword}
      </div>
    </FavoriteExcludeAutocompleteOption>
  );
}

export function KeywordPreferences() {
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 250);
  const { createAuthHeader } = useAuth();

  const {
    data: _keywordPreferences,
    isLoading: isKeywordPreferencesLoading,
    deleteKeywordPreferenceMutation: deleteMutation,
  } = useKeywordPreferences();

  const keywordPreferences = _keywordPreferences || [];

  const favoriteKeywords = useMemo(
    () =>
      keywordPreferences
        .filter((i) => i.status === "FAVORITED")
        .map((i) => i.keyword),
    [keywordPreferences],
  );
  const excludedKeywords = useMemo(
    () =>
      keywordPreferences
        .filter((i) => i.status === "EXCLUDED")
        .map((i) => i.keyword),
    [keywordPreferences],
  );

  const interleaved = useMemo(() => {
    const canonical = initialKeywords.map((i) => ({
      isFreeText: i.isFreeText,
      keyword: i.keyword,
      status: favoriteKeywords.includes(i.keyword)
        ? "FAVORITED"
        : excludedKeywords.includes(i.keyword)
          ? "EXCLUDED"
          : (null as UserPreferenceStatusEnum | null),
    }));

    const freeText = keywordPreferences
      .filter(
        (k) =>
          !initialKeywords
            .map((i) => i.keyword.toLowerCase())
            .includes(k.keyword.toLowerCase()),
      )
      .map((k) => ({
        isFreeText: true,
        keyword: k.keyword,
        status: k.status,
      }));

    const combined = canonical
      .concat(freeText)
      .sort((a, b) =>
        a.keyword.toLowerCase().localeCompare(b.keyword.toLowerCase()),
      );

    if (
      debouncedSearch &&
      !combined.map((c) => c.keyword).includes(debouncedSearch)
    ) {
      return combined.concat({
        isFreeText: true,
        keyword: debouncedSearch,
        status: null,
      });
    }

    return combined;
  }, [favoriteKeywords, excludedKeywords, debouncedSearch]);

  const isLoading = isKeywordPreferencesLoading;

  if (isLoading) {
    return <></>;
  }

  return (
    <PreferenceContainer sectionTitle="Keywords">
      <Popover
        onOpenChange={() => {
          setSearch("");
        }}
      >
        <PopoverTrigger className="md:w-[440px]" asChild>
          <Button
            variant="outlined"
            role="combobox"
            className="artemis-body1 justify-start gap-x-2 text-black"
          >
            <HeroIcon option={HeroIconOption.MagnifyingGlass} />
            Search for a keyword
          </Button>
        </PopoverTrigger>
        <PopoverContent className="popover-content-width-full overflow-y-auto rounded-xl p-0">
          <Command shouldFilter={false}>
            <CommandInput
              placeholder="Search for a keyword"
              className="h-9"
              onChangeCapture={(e) => setSearch(e.currentTarget.value)}
            />
            <CommandList>
              {isLoading && (
                <CommandLoading>
                  <></>
                </CommandLoading>
              )}
              <CommandGroup>
                {interleaved
                  .filter((k) =>
                    k.keyword
                      .toLowerCase()
                      .includes(debouncedSearch.toLowerCase()),
                  )
                  .slice(0, 50)
                  .map((keyword, ix) => (
                    <div key={keyword.keyword} className="m-0 p-0">
                      {ix > 0 && <Separator orientation="horizontal" />}
                      <KeywordPreferenceAutocompleteOption
                        keyword={keyword.keyword}
                        status={keyword.status}
                        isFreeText={keyword.isFreeText}
                      />
                    </div>
                  ))}
              </CommandGroup>
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>
      <div className="container flex flex-col gap-y-2 p-0">
        <div className="flex flex-row items-center justify-start gap-x-4">
          <p className="my-2">Favorites</p>
        </div>

        {favoriteKeywords.length === 0 ? (
          <NoStatuses status={"FAVORITED"} label="keywords" />
        ) : (
          <ToggleSelectorContainer>
            {interleaved
              .filter((p) => p.status === "FAVORITED")
              .map((keywordPreference) => (
                <div
                  key={keywordPreference.keyword}
                  className="flex size-full flex-row items-center justify-center rounded-2xl border-2 border-brand-primary bg-surface-brand-50 px-2 py-1"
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
                      <p className="artemis-body1">
                        {keywordPreference.keyword}
                      </p>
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
            {" "}
            {interleaved
              .filter((p) => p.status === "EXCLUDED")
              .map((keywordPreference) => (
                <div
                  key={keywordPreference.keyword}
                  className="rounded-2xl border border-black px-2 py-1"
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
                      <p className="artemis-body1">
                        {keywordPreference.keyword}
                      </p>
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
