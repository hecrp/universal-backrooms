# Backrooms Explorer

A static, read-only explorer for the conversations stored in `BackroomsLogs/`. Every session is
prerendered as its own page and shown as a terminal transcript, with the ANSI colours the models
emitted preserved.

There is no server and no database: at build time `scripts/build-data.mjs` reads the logs and
writes the dataset, and SvelteKit prerenders one HTML page per session. The output in `build/`
can be hosted anywhere that serves static files (Vercel, Netlify, Cloudflare Pages, GitHub Pages).

## Local development

```bash
cd log-viewer/frontend
npm install
npm run dev        # http://127.0.0.1:5173
```

`npm run dev` and `npm run build` regenerate the dataset first. To rebuild it on its own, after
adding new logs, run `npm run data`.

To read logs from somewhere else, set `LOGS_PATH` (relative to `log-viewer/frontend/` or absolute):

```bash
LOGS_PATH=/path/to/BackroomsLogs npm run build
```

## Deploy to Vercel

1. Commit the logs you want to publish. The build reads `BackroomsLogs/` from the repository, so any
   untracked folders won't exist on Vercel.
2. In Vercel, choose **Add New → Project** and import the repository.
3. Set **Root Directory** to `log-viewer/frontend`. Build settings come from `vercel.json`
   (`npm run build`, output `build`). No environment variables are needed.
4. Deploy. Every push to the main branch publishes a new version.

To deploy from the CLI instead, set the Root Directory to `log-viewer/frontend` in the project
settings and run the command from the **repository root**, so `BackroomsLogs/` is uploaded too.
`.vercelignore` at the root keeps virtualenvs and other folders out of the upload.

```bash
npx vercel        # preview
npx vercel --prod # production
```

## Publishing controls

- `exclude.json` is a list of session ids (log file names without `.json`) that are left out of the
  public site.
- Sessions with no turns are skipped automatically.
- The build fails if a transcript contains something that looks like an API key (Anthropic, OpenAI,
  Hugging Face, AWS, GitHub or Slack token patterns).

## What's inside

| Path | Purpose |
| --- | --- |
| `scripts/build-data.mjs` | Normalises logs into `src/lib/data/index.json` and `static/data/s/<id>.json` |
| `src/routes/+page.svelte` | Landing page |
| `src/routes/s/[id]/` | Session page (prerendered for every log) |
| `src/routes/about/` | Background and system prompts |
| `src/lib/components/Terminal.svelte` | Transcript renderer, turn navigation, focus/fullscreen, replay |
| `src/lib/components/SessionIndex.svelte` | Search, filters and sorting |

## Keyboard

| Key | Action |
| --- | --- |
| `/` or `⌘K` | Search sessions |
| `j` / `k` | Next / previous turn |
| `g` / `G` | First / last turn |
| `[` / `]` | Previous / next session |
| `f` | Focus mode (hides everything but the terminal) |
| `F` | Fullscreen |
| `w` | Toggle line wrap |
| `+` / `-` / `0` | Text size |
| `r` | Replay the session as it unfolded |
| `c` | Copy a link to the current turn |
| `R` | Random session |
| `?` | All shortcuts |
