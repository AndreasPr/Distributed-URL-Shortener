import { QrCode } from "lucide-react";
import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/qr-codes");
import { Intro } from "../../components/marketing/Intro";
import dynamic from "next/dynamic";
const Studio = dynamic(() => import("../../components/marketing/Studio").then(m=>m.Studio));
import { Action } from "../../components/marketing/Parts";
export default function Page() {
  return (
    <Site path="/qr-codes">
      <div className="w-full max-w-7xl mx-auto space-y-16 py-12 px-4 sm:px-6">
        <Intro path="/qr-codes" label="QR studio" wide />
        <Studio />
        <div className="space-y-6">
          <div className="text-center space-y-2">
            <h2 className="text-center text-2xl font-bold tracking-tight">
              Before you print
            </h2>
            <p className="text-sm">
              A static QR code keeps the address you choose today.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              [
                "Fixed address",
                "Changing the encoded address requires a new code.",
              ],
              [
                "Local generation",
                "Your browser creates the files. This tool does not count scans.",
              ],
              [
                "Test the result",
                "Scan a proof at its intended size and in the lighting where it will be used.",
              ],
            ].map(([heading, body]) => (
              <div className="panel p-6 space-y-3" key={heading}>
                <QrCode
                  className="size-9 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-primary p-2"
                  aria-hidden
                />
                <h3 className="text-sm font-bold">{heading}</h3>
                <p className="text-xs leading-relaxed">{body}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="p-8 sm:p-10 rounded-2xl border border-slate-200 dark:border-white/10 bg-linear-to-b from-blue-50/50 to-white dark:from-blue-950/20 dark:to-[#0f111a] flex flex-col sm:flex-row items-center justify-between gap-6">
          <h2 className="text-lg font-bold">Need a short address too?</h2>
          <Action href="/">Explore short links</Action>
        </div>
      </div>
    </Site>
  );
}
