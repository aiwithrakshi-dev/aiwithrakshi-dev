# Portfolio site (earlier version, kept for reference)

React + TypeScript + Vite. This site is no longer deployed: GitHub Pages now publishes only `redirect/`
(see `.github/workflows/deploy.yml`), which forwards visitors to https://aiwithrakshith.tech.

- Edit your bio, projects, process and links in `src/data/profile.ts`.
- The AI tools list is `public/data/tools.json`, an array of `{ n, d, c, l?, b? }`: `n` the name, `d` the domain (the card
  links to `https://<d>`, so `d` can carry a path, as in `adobe.com/products/premiere.html`), `c` the category (the filter
  buttons are the distinct values), `l` the logo as a `data:` URL (without one the tile shows the first letter of the name)
  and `b` an optional CSS background for the logo tile. An entry that is not an object with string `n`, `d` and `c` (and
  string `l` and `b`, if present) is skipped. If the file cannot be loaded or is not a list, the AI stack section says so, and
  a list with no valid entry shows "There are no tools to show."
- The `icon` of each entry in `areas` is one of the names in `IconName`, which are the files in `public/icons/` without `.svg`
  (`ai`, `bell`, `bot`, `fingerprint`, `night`, `wifi`). To add an icon, put its SVG in that folder and add its name to `IconName`.
- `npm ci`, then `npm run dev` to preview, `npm run build` to build (it type-checks first) and `npm run lint` for oxlint.
  Needs Node 20.19+ or 22.12+, which is what Vite 8 and oxlint require.
