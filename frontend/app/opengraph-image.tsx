import { brand, BrandMark } from "../components/Brand";
import { ImageResponse } from "next/og";
export const alt = "Relaymark — Short links and click analytics";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          background: brand.night,
          color: brand.white,
          padding: 80,
          width: "100%",
          height: "100%",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 22,
            fontSize: 68,
            fontWeight: 700,
          }}
        >
          <BrandMark size={88} />
          Relaymark
        </div>
        <div style={{ fontSize: 32, marginTop: 40, color: brand.sky }}>
          Links · Analytics · Abuse review
        </div>
        <div style={{ fontSize: 26, marginTop: 40 }}>
          Create short links and track clicks with your team.
        </div>
      </div>
    ),
    size,
  );
}
