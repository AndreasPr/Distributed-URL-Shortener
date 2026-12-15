import { Site } from "../components/marketing/Site";
import { privateMetadata } from "../components/marketing/metadata";
export const metadata = privateMetadata(
  "Page not found",
  "Check the address or return home.",
);
import { SystemPage } from "../components/SystemPage";
export default function NotFound() {
  return (
    <div data-relaymark-not-found>
      <Site path="/404">
        <SystemPage missing />
      </Site>
    </div>
  );
}
