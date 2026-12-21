"use client";
import { utmKeys, type UTMValues } from "../lib/utm";
import { Input } from "./ui/input";
export function UTMFields({
  expanded,
  values,
  onChange,
  replace,
  onReplace,
}: {
  expanded?: boolean;
  values: UTMValues;
  onChange: (value: UTMValues) => void;
  replace: boolean;
  onReplace: (value: boolean) => void;
}) {
  return (
    <details open={expanded || undefined}>
      <summary className="min-h-11 cursor-pointer">Add UTM parameters</summary>
      <div
        className={
          expanded
            ? "grid gap-3 sm:grid-cols-3 text-xs [&>label:last-child]:col-span-full"
            : "grid gap-3"
        }
      >
        {utmKeys.map((key) => (
          <label key={key}>
            {key.replace("utm_", "UTM ")}
            <Input
              value={values[key] || ""}
              maxLength={100}
              onChange={(e) => onChange({ ...values, [key]: e.target.value })}
            />
          </label>
        ))}
        <label className="flex min-h-11 items-center gap-2">
          <input
            type="checkbox"
            checked={replace}
            onChange={(e) => onReplace(e.target.checked)}
          />
          Replace existing UTM values (otherwise keep them)
        </label>
      </div>
    </details>
  );
}
