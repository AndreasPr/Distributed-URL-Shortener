import { LegalPage } from "../../components/LegalPage";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/subprocessors");
export default function Page() {
  return (
    <LegalPage
      path="/subprocessors"
      sections={[
        [
          "Overview",
          "The following list describes the hosted configuration. Optional providers depend on the features in use.",
        ],
        [
          "Hosting and storage",
          <table className="w-full text-left" key="providers">
            <thead>
              <tr>
                <th>Provider</th>
                <th>Role</th>
              </tr>
            </thead>
            <tbody>
              {[
                ["Vercel", "Frontend requests"],
                [
                  "Render",
                  "API, workers and Key Value for cache, counters and pending events",
                ],
                ["Supabase", "Authentication and PostgreSQL data"],
                ["Cloudflare", "Turnstile security challenges"],
                ["Grafana Cloud", "Metrics and traces"],
              ].map(([provider, role]) => (
                <tr key={provider} className="border-t">
                  <th scope="row" className="py-3 pr-3">
                    {provider}
                  </th>
                  <td>{role}</td>
                </tr>
              ))}
            </tbody>
          </table>,
        ],
        [
          "Security and monitoring",
          "Cloudflare Turnstile processes challenge data. Grafana Cloud can receive metrics and traces. Hosting providers may record request addresses.",
        ],
        [
          "Optional services",
          "Google or GitHub handles sign-in when selected. If Gemini is enabled, Google receives limited domain and path data without query strings or fragments. Free-tier inputs may be used to improve models.",
        ],
        [
          "Deployment differences",
          "Self-hosted installations can use different providers. Ask the operator which services are enabled before sharing sensitive information.",
        ],
      ]}
    />
  );
}
