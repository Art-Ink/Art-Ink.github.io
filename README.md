# Melanies Blog

Personal blog built with [Astro](https://astro.build) and the [Pilcrow](https://github.com/ondelva/astro-theme-pilcrow) theme (MIT), deployed as a static site.

## Quick Start

```sh
pnpm install
pnpm dev           # http://localhost:4321
```

## Installation

Requires Node.js 22.12+ and pnpm. The exact pnpm version is pinned in `package.json` (`packageManager`); newer pnpm versions switch to it automatically.

```sh
brew install node pnpm
pnpm install
```

## Usage

| Command        | Action                                  |
| :------------- | :-------------------------------------- |
| `pnpm dev`     | Start local dev server                  |
| `pnpm build`   | Build the production site to `./dist/`  |
| `pnpm preview` | Preview the production build locally    |
| `pnpm check`   | Type and template check (`astro check`) |
| `pnpm lint`    | ESLint                                  |
| `pnpm format`  | Prettier                                |

Run `pnpm check && pnpm build` after changes.

### Writing a post

Create a Markdown file in `src/content/blog/`, e.g. `mein-beitrag.md`:

```markdown
---
title: 'Titel'
description: 'Kurze Zusammenfassung, höchstens 160 Zeichen'
pubDate: 2026-12-15
heroImage: ../../assets/blog/bild.jpg # optional
heroAlt: 'Bildbeschreibung' # required with heroImage
tags: [notizen] # optional
draft: true # optional, drafts only show in dev
---

Text in Markdown.
```

The file name becomes the URL: `/blog/mein-beitrag/`. The schema lives in `src/content.config.ts`, the theme's content guide in `docs/content.md`.

### Writing in the browser (Sveltia CMS)

The editor is served at `/admin`. Saving commits to GitHub, the host rebuilds automatically.

Sign-in uses a GitHub personal access token:

1. GitHub: Settings, Developer settings, Personal access tokens, Fine-grained tokens, Generate new token.
2. Repository access: only this repository.
3. Permissions: **Contents** read and write (Metadata read is added automatically).
4. On `/admin`, choose "Sign In with Token" and paste the token. It is stored in the browser's local storage.

Locally, `pnpm dev` and `http://localhost:4321/admin` in Chrome or Edge, then "Work with Local Repository", edits the files directly without a token.

Config: `public/admin/config.yml` (fields mirror `src/content.config.ts`). Images are stored in `src/assets/blog/`.

### Where to change what

| What                                | File                                                                     |
| :---------------------------------- | :----------------------------------------------------------------------- |
| Site name, URL, author, navigation  | `src/config.ts`                                                          |
| Colours and fonts                   | `@theme` block in `src/styles/global.css`                                |
| Homepage text and sections          | `src/pages/index.astro`                                                  |
| UI strings (German)                 | `src/i18n/de.ts`                                                         |
| Über mich, Impressum, Datenschutz   | `src/pages/*.mdx`                                                        |
| Logo, favicon, default social image | `src/assets/logo.svg`, `public/favicon.svg`, `src/assets/og-default.png` |

`AGENTS.md` and `docs/` contain the theme's own guides.

### Deployment (Cloudflare Pages)

1. Push the repo to GitHub.
2. Cloudflare dashboard: Workers & Pages, Create, Pages, Connect to Git.
3. Framework preset **Astro**, build command `pnpm build`, output `dist`.
4. Add the custom domain under the project's Custom domains.

## Configuration

No environment variables required. Before going live:

- `src/config.ts`: set `site.url` to the real domain (canonical URLs, RSS, sitemap).
- `public/admin/config.yml`: set `backend.repo` to the GitHub `user/repo`.
- `src/pages/impressum.mdx` and `src/pages/datenschutz.mdx`: replace placeholders in brackets.
- `src/assets/og-default.png`: replace the theme's default social preview image.
- Keep `analytics.provider` in `src/config.ts` at `null`, or extend the Datenschutz page accordingly.

## Stats

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Astro                    25          916          822           23           71
 CSS                       1          384          334           33           17
 HTML                      1           12           11            1            0
 JavaScript                3          146          123           15            8
 JSON                      2           52           52            0            0
 MDX                       3           57            0           39           18
 SVG                       2            9            9            0            0
 Plain Text                3          279            0          225           54
 TypeScript               12          314          267           21           26
 YAML                      2           77           57           16            4
─────────────────────────────────────────────────────────────────────────────────
 Markdown                  5          224            0          167           57
 |- Markdown               1           11            0           10            1
 (Total)                              235            0          177           58
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                    59         2481         1675          550          256
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```
