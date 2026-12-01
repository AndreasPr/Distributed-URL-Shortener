# 0056: Browser-only static QR codes

## Context

Users need printable short links without sending URLs to another service. The
prototype's pseudorandom grid is not a QR encoder and its scan-analytics and plan
claims are unsupported.

## Decision

Use exact MIT-licensed uqr 0.1.3 only for its module matrix. Add a four-module
quiet zone ourselves, render the preview with React SVG primitives, serialize
fixed SVG primitives for export, and rasterize integer-size modules on canvas.
Use independent Apache-2.0 jsqr 1.4.0 only in development tests to decode matrices.
No destination, network call, storage, backend write or entitlement is involved.

Encode the configured short URL verbatim; reject missing/invalid URLs and
credentials. Demo uses demo.invalid and sample-prefixed filenames. Require darker
foreground and at least 4:1 contrast for downloads. PNG cells are integer pixels
centered in the selected canvas to avoid interpolation blur. Defer object-URL
revocation by one second to let the browser consume the download.

## Consequences

Scanning produces an ordinary redirect click, not separately tracked QR analytics.
Static printed codes inherit link expiry/deletion and abuse enforcement. Contrast
and successful decoder tests do not guarantee every camera/print will scan.
Browsers cannot reliably report silent download blocking: say “Download requested,”
explain where to check, and handle observable failures with an error message.

Step 15.13e must not count locally generated QR codes as entitlements. The chosen
encoder has no runtime dependencies or install hooks; package/audit evidence and
maintenance limitations are recorded in design-qr-verification.md.
