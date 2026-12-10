# Portfolio site (earlier version, kept for reference)

React + TypeScript + Vite. This site is no longer deployed: GitHub Pages now publishes only `redirect/`
(see `.github/workflows/deploy.yml`), which forwards visitors to https://aiwithrakshith.tech.

- Edit your bio, projects, process and links in `src/data/profile.ts`.
- The AI tools list is `public/data/tools.json`, an array of `{ n, d, c, l, b? }`: `n` the name, `d` the domain (the card
  links to `https://<d>`), `c` the category (the filter buttons are the distinct values), `l` the logo as a `data:` URL and
  `b` an optional CSS background for the logo tile. If the file cannot be loaded, the AI stack section says so.
- `npm ci`, then `npm run dev` to preview, `npm run build` to build (it type-checks first) and `npm run lint` for oxlint.
  Needs Node 20.19+ or 22.12+, which is what Vite 8 and oxlint require.
