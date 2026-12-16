# 0066 — One palette and one brand mark

**Status** Accepted

## Context
During the migration, only v2 wrappers inherited the blue palette. Portals mounted on the body, demo screens and error boundaries could still use teal. The favicon and app mark used different geometry from the marketing mark.

## Decision
Retire the temporary palette scoping rule. Define the light and dark palettes on `:root` and `.dark`. Keep `data-design="v2"` for component styling. Keep user-selected bio and QR colors independent.

Use `components/Brand.tsx` for the two nodes, diagonal and corners in every size. Marketing re-exports it. Render the same component into the Open Graph image and serialize it for the SVG favicon and 180 px Apple PNG. Keep the square blue and the glyph white in both themes.

## Consequences
Body portals inherit the page palette. A mark change requires regenerating both icons. `tests/brand.test.cjs` checks the serialized SVG and raster output, checks the Open Graph component reference and rejects retired colors and arrow geometry in frontend sources. `e2e/brand.spec.ts` checks browser paint and accessibility in both themes.
