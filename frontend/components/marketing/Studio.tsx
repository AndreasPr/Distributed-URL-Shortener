"use client";
import { Copy, Download, FileImage, Palette, ScanLine } from "lucide-react";
import { useMemo, useState, useRef } from "react";
import {
  buildMatrix,
  validColors,
  renderSvg,
  drawPng,
  type Correction,
} from "../../lib/qr-code";
import { BrandMark, brand as palette, qrInk } from "../Brand";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
export function Studio() {
  const preview = useRef<SVGSVGElement>(null);
  const [framed, frame] = useState(false),
    [caption, label] = useState("SCAN ME"),
    [corners, setCorners] = useState("Rounded"),
    [brand, setBrand] = useState(false);
  const [url, setUrl] = useState("https://example.org/guide"),
    [fg, ink] = useState(palette.blue),
    [bg, paper] = useState(palette.white),
    [level, setLevel] = useState<Correction>("M"),
    [message, setMessage] = useState("");
  const result = useMemo(() => {
    try {
      if (!validColors(fg, bg))
        throw Error(
          "Choose darker ink and a lighter background with at least 4:1 contrast.",
        );
      return { matrix: buildMatrix(url, level) };
    } catch {
      return {
        error: validColors(fg, bg)
          ? "Use a shorter, complete HTTP or HTTPS address without credentials."
          : "Choose darker ink and a lighter background with at least 4:1 contrast.",
      };
    }
  }, [url, fg, bg, level]);
  const matrix = result.matrix;
  function download(format: "svg" | "png") {
    if (!matrix) return;
    function save(blob: Blob | null) {
      if (!blob) {
        setMessage("Download unavailable.");
        return;
      }
      const link = document.createElement("a");
      link.download = "relaymark-static." + format;
      link.href = URL.createObjectURL(blob);
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
    if (framed && preview.current) {
      // Serialize only our SVG. React escapes the caption, and the destination is encoded only in modules.
      const image = preview.current.cloneNode(true) as SVGSVGElement;
      image.removeAttribute("class");
      image.setAttribute("width", "1024");
      image.setAttribute("height", "1152");
      const svg = new Blob([new XMLSerializer().serializeToString(image)], {
        type: "image/svg+xml",
      });
      if (format === "svg") return save(svg);
      const img = new Image();
      const source = URL.createObjectURL(svg);
      img.onload = () => {
        URL.revokeObjectURL(source);
        const canvas = document.createElement("canvas");
        canvas.width = 1024;
        canvas.height = 1152;
        canvas.getContext("2d")!.drawImage(img, 0, 0);
        canvas.toBlob(save);
      };
      img.onerror = () => {
        URL.revokeObjectURL(source);
        setMessage("Download unavailable.");
      };
      img.src = source;
      return;
    }
    if (format === "svg")
      save(new Blob([renderSvg(matrix, fg, bg)], { type: "image/svg+xml" }));
    else {
      const canvas = document.createElement("canvas");
      drawPng(canvas, matrix, 1024, fg, bg);
      canvas.toBlob(save);
    }
  }
  return (
    <div className="grid lg:grid-cols-12 gap-8 items-start">
      <section className="lg:col-span-7 panel p-6 space-y-6 text-xs font-medium [&_legend]:font-semibold [&_legend]:mb-2">
        <h2 className="flex items-center gap-2 font-semibold text-base leading-none tracking-tight">
          <Palette aria-hidden className="size-4 text-primary" />
          Customize your code
        </h2>
        <label className="block space-y-2">
          Destination URL
          <Input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
          />
        </label>
        <p className="text-xs">
          The sample address is for preview. Replace it before downloading.
        </p>
        <fieldset>
          <legend>Color presets</legend>
          <div className="flex gap-2 flex-wrap mt-2">
            {Object.entries({
              Blue: palette.blue,
              ...qrInk,
            }).map(([name, value]) => (
              <Button
                key={name}
                variant="outline"
                aria-pressed={fg === value && bg === palette.white}
                onClick={() => {
                  ink(value);
                  paper(palette.white);
                }}
              >
                <svg width="16" height="16" aria-hidden>
                  <circle cx="8" cy="8" r="8" fill={value} />
                </svg>
                {name}
              </Button>
            ))}
          </div>
        </fieldset>
        <div className="grid sm:grid-cols-2 gap-4">
          <label>
            Foreground
            <Input
              type="color"
              value={fg}
              onChange={(e) => ink(e.target.value)}
            />
            {fg}
          </label>
          <label>
            Background
            <Input
              type="color"
              value={bg}
              onChange={(e) => paper(e.target.value)}
            />
            {bg}
          </label>
        </div>
        <fieldset>
          <legend>Error correction</legend>
          <div className="flex flex-wrap gap-2 mt-2">
            {(["L", "M", "Q", "H"] as const).map((value) => (
              <Button
                key={value}
                variant={level === value ? "default" : "outline"}
                className="min-w-11"
                aria-pressed={level === value}
                onClick={() => setLevel(value)}
              >
                {value}
              </Button>
            ))}
          </div>
        </fieldset>
        <fieldset className="space-y-3">
          <legend>Frame and caption</legend>
          <label className="flex min-h-11 items-center gap-2">
            <input
              type="checkbox"
              checked={framed}
              onChange={(e) => frame(e.target.checked)}
            />
            Include frame
          </label>
          {framed && (
            <>
              <label className="block">
                Frame caption
                <Input
                  maxLength={18}
                  value={caption}
                  onChange={(e) => label(e.target.value)}
                />
              </label>
              <div className="flex gap-2 flex-wrap">
                {["Square", "Rounded", "Dots"].map((style) => (
                  <Button
                    key={style}
                    variant={corners === style ? "default" : "outline"}
                    aria-pressed={corners === style}
                    onClick={() => setCorners(style)}
                  >
                    {style}
                  </Button>
                ))}
              </div>
              <label className="flex min-h-11 items-center gap-2">
                <input
                  type="checkbox"
                  checked={brand}
                  onChange={(e) => setBrand(e.target.checked)}
                />
                Include brand mark below code
              </label>
            </>
          )}
        </fieldset>
        <p>
          Higher correction adds redundancy. We keep the corner squares and
          quiet zone clear for scanning.
        </p>
      </section>
      <section className="lg:col-span-5 space-y-4">
        <div className="panel p-6 text-center space-y-6 bg-linear-to-b from-blue-50/40 dark:from-blue-950/20">
          <h2 className="font-semibold text-base leading-none tracking-tight flex items-center gap-2 justify-center">
            <ScanLine aria-hidden className="size-4 text-primary" />
            Live preview
          </h2>
          {matrix ? (
            <svg
              ref={preview}
              role="img"
              aria-label="Static QR preview"
              className="mx-auto w-full max-w-[280px] shadow-md p-6 rounded-2xl bg-white border border-slate-200"
              viewBox={
                framed
                  ? "0 0 1024 1152"
                  : "0 0 " + matrix.length + " " + matrix.length
              }
              shapeRendering="crispEdges"
            >
              {framed && (
                <>
                  <rect
                    width="1024"
                    height="1152"
                    rx={corners === "Rounded" ? 64 : 0}
                    fill={fg}
                  />
                  {corners === "Dots" &&
                    [32, 992].map((x) => (
                      <circle key={x} cx={x} cy="32" r="15" fill={bg} />
                    ))}
                  <text
                    x="512"
                    y="1080"
                    fontFamily="sans-serif"
                    fontSize="54"
                    textAnchor="middle"
                    fill={bg}
                  >
                    {caption}
                  </text>
                  {brand && (
                    <g transform="translate(488 1092)">
                      <BrandMark size={48} />
                    </g>
                  )}
                </>
              )}
              <svg
                x={framed ? 64 : 0}
                y={framed ? 64 : 0}
                width={framed ? 896 : matrix.length}
                height={framed ? 896 : matrix.length}
                viewBox={"0 0 " + matrix.length + " " + matrix.length}
              >
                <rect width="100%" height="100%" fill={bg} />
                <path
                  fill={fg}
                  d={matrix
                    .map((row, y) =>
                      row
                        .map((cell, x) =>
                          cell ? "M" + x + " " + y + "h1v1h-1z" : "",
                        )
                        .join(""),
                    )
                    .join("")}
                />
              </svg>
            </svg>
          ) : (
            <p role="alert">{result.error}</p>
          )}
          <div className="grid grid-cols-2 gap-2.5 [&_button]:px-1 [&_button]:text-xs">
            <Button
              className="col-span-2 bg-brand text-paper gap-2"
              disabled={!matrix}
              onClick={() => download("svg")}
            >
              <Download aria-hidden size={16} />
              Download SVG
            </Button>
            <Button
              variant="outline"
              className="gap-1 whitespace-normal"
              disabled={!matrix}
              onClick={() => download("png")}
            >
              <FileImage aria-hidden size={16} /> Download PNG
            </Button>
            <Button
              variant="outline"
              disabled={!matrix}
              className="gap-1 whitespace-normal"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(url);
                  setMessage("Address copied.");
                } catch {
                  setMessage("Select and copy the destination above.");
                }
              }}
            >
              <Copy aria-hidden size={16} /> Copy address
            </Button>
          </div>
          <p role="status">{message}</p>
        </div>
        <p className="rounded-xl border border-blue-200 dark:border-blue-900 bg-blue-50 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200 p-4 font-mono text-xs">
          SVG vector · PNG 1024 × {framed ? 1152 : 1024} · Static destination
        </p>
      </section>
    </div>
  );
}
