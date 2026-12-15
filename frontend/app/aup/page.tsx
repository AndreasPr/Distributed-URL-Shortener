import { LegalPage } from "../../components/LegalPage";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/aup");
export default function Page() {
  return (
    <LegalPage
      path="/aup"
      sections={[
        [
          "Scope",
          "These rules apply to anonymous submissions, accounts and integrations.",
        ],
        [
          "Your destinations",
          "Only share links you are entitled to distribute. Do not use links for phishing, malware, impersonation, spam or illegal material.",
        ],
        [
          "Automation",
          "Do not evade security checks or bypass quotas using other accounts or keys.",
        ],
        [
          "Safety checks",
          "Automated checks can warn visitors or block access. A warning does not guarantee safety.",
        ],
        [
          "Takedowns",
          "We may warn visitors, block a destination or suspend its creator. Submit the short code on the abuse page. A report starts review and does not guarantee removal.",
        ],
        [
          "Reporting",
          "Choose a category and complete the security challenge. Review times vary.",
        ],
        [
          "Your responsibility",
          "Check what your automated tools publish and remove harmful links promptly.",
        ],
      ]}
    />
  );
}
