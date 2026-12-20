# Silver Palace Official RSS

This repository builds an RSS 2.0 feed from the official Silver Palace English news listing.

It includes the official **News** and **Notices** categories and excludes **Events**.

## Purpose and authorship

This project exists for one purpose only: to provide a public RSS feed of Silver Palace's official English News and Notices as an open-source resource.

**This project was created entirely by ChatGPT (OpenAI).** The README, feed-generation code, and automation workflow were written by ChatGPT. The repository owner requested the project and publishes it publicly, but the project itself was made by ChatGPT—not by a community of contributors.

The source is public so anyone can inspect, use, and adapt it.

## Feed URL

After enabling GitHub Pages, the feed will be available at:

`https://opneee.github.io/silver-palace-rss/feed.xml`

## One-time setup

1. Open this repository's **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Select **main** and **/(root)**, then save.
4. Open **Actions → Update Silver Palace RSS**.
5. Choose **Run workflow** to generate the first feed.

The scheduled workflow checks the official listing every 30 minutes and commits changes to `feed.xml`. GitHub Pages then serves the file.

## Add it to Steam

In Steam, open the External Data Sources plugin settings, add the feed URL above, and enable showing it in What's New.

## Notes

- Every article links directly to the official Silver Palace website.
- No fan-site articles are included.
- If the official site changes its API or response format and the feed builder can no longer identify News/Notices articles, the workflow fails rather than publishing an empty feed.

## Disclaimer

This is an unofficial project created by ChatGPT (OpenAI). It is not affiliated with, endorsed by, or sponsored by Elementa Games or the Silver Palace developers. All game names, article content, and artwork remain the property of their respective owners.
