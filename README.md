# BH Media Feeds

A small, free GitHub Pages RSS hub for **notifications** about Pakistani dramas, movies, TV, cybersecurity, technology, AI, Linux and gaming.

> This project collects and republishes feed metadata (titles, summaries, publication dates and source links). It does **not** download videos, create torrent/magnet links, bypass DRM, or turn YouTube links into downloadable files.

## What it does

- Reads regular RSS/Atom feeds.
- Resolves YouTube channel handles (such as `@HUMTV`) to channel IDs and reads their public YouTube RSS feeds.
- Combines items into category feeds under `feeds/`.
- Deduplicates entries and keeps the newest items.
- Runs automatically with GitHub Actions and publishes the XML files using GitHub Pages.

## 1. Create the GitHub repository

1. Create a new public repository named `bh-media-feeds` on GitHub.
2. Upload all files and folders from this project to the repository root.
3. Open **Settings → Pages**.
4. Under **Build and deployment**, choose **GitHub Actions**.
5. Open **Actions** and enable workflows if GitHub asks.

The workflow runs every 6 hours and can also be started manually from **Actions → Update RSS feeds → Run workflow**.

## 2. Feed URLs for Maglev

After the first successful workflow run, your feeds will be available at:

```text
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/pakistani-dramas.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/movies-tv.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/cybersecurity.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/technology-ai.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/linux-open-source.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/gaming.xml
https://YOUR-GITHUB-USERNAME.github.io/bh-media-feeds/feeds/all.xml
```

Replace `YOUR-GITHUB-USERNAME` with your GitHub username. Add the URLs to Maglev as ordinary RSS feeds. These are **notification feeds**, not torrent feeds.

## 3. Configure sources

Edit `sources.json`.

### YouTube channels

The project accepts YouTube channel handles. The updater fetches the public channel page to discover its channel ID, then reads YouTube's public RSS endpoint. Example:

```json
{
  "name": "HUM TV",
  "handle": "@HUMTV"
}
```

If a channel cannot be resolved automatically, use its channel ID instead:

```json
{
  "name": "Channel name",
  "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx"
}
```

Find a channel ID from the channel's YouTube page (About / Share channel) or its page source. Do not use a video ID or playlist ID.

### Regular RSS sources

Each source has a `name` and `url`. Add or remove sources as needed. Some publishers may block automated requests, change their RSS URL, or temporarily fail; the workflow will report failures and continue with other sources.

## 4. Update schedule

The workflow is scheduled every 6 hours. GitHub Actions scheduled runs can be delayed during busy periods. You can also run it manually.

## 5. Troubleshooting

- **404 on feed URL:** wait for the first successful Pages deployment and check Settings → Pages.
- **No items:** check the workflow log and the source URL. Some feeds may not publish new items frequently.
- **YouTube channel missing:** replace the handle with the channel's exact `channel_id` in `sources.json`.
- **Maglev says “No torrent link”:** expected. These are news/notification feeds and their items point to original articles or YouTube videos. A notification feed does not contain a torrent or magnet link.
- **No YouTube downloads:** this project only lists official channel uploads. Open the original YouTube link to watch. Downloading depends on the rights holder and the app's supported download methods.

## Privacy and safety

The workflow only fetches public feed/channel pages. Do not add passwords, cookies, API keys or private URLs to `sources.json`.
