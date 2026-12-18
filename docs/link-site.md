# Link-in-bio site

Free static site on GitHub Pages, built from `site/` by `.github/workflows/pages.yml` (on main pushes to `site/**`, daily 07:23 UTC, or manual).

Live URL once enabled: https://wnted.github.io/faceless-video-niche-research/ (hub) with `/quiz/`, `/facts/`, `/stoic/`, `/es/`, `/privacy/`.

## What each channel page has
- Subscribe on YouTube and TikTok buttons.
- Latest videos from the channel's public RSS feed (no API key). Thumbnails only; the player loads on tap via youtube-nocookie. If YouTube fails during a build, the last deployed `feeds.json` is reused.
- Shop: digital product slots (Gumroad or Payhip). Empty `url` shows "Coming soon".
- Recommended: Amazon search links tagged `bigbrainqui04-20`, with the required Associates disclosure above them and in every footer. Add `"asin": "B0..."` to a pick for a direct product link.
- No email, no forms, no cookies, no analytics. Privacy policy at `/privacy/`.

## Edit
Everything is in `site/config.json`: names, taglines, colors, channel IDs, products, picks. A channel with an empty `channel_id` and a `handle` gets its ID looked up at build time (stoic uses `@TheOldStoa`, which works as soon as that handle exists). Spanish needs its `channel_id` filled in.

Build locally: `python site/build.py --out _site` (add `--offline` to skip the network).

Pages will not deploy until it is enabled. Until then the workflow builds and skips the deploy job without failing.

## Jacob steps
1. GitHub Pages on a private repo needs GitHub Pro. It is free with the GitHub Student Developer Pack (high school students qualify, you upload proof of enrolment): https://education.github.com/pack . Making the repo public is the other option, but don't: state/ holds encrypted tokens and the whole strategy.
2. Turn on Pages with Source "GitHub Actions": https://github.com/Wnted/faceless-video-niche-research/settings/pages (or the main chat runs `gh api -X POST repos/Wnted/faceless-video-niche-research/pages -f build_type=workflow`), then run the `pages` workflow once.
3. Add the site URL to your Amazon Associates website list: https://affiliate-program.amazon.com/home/account (Account settings > Edit your website and mobile app list).
4. Put the channel page link in each bio. YouTube: https://studio.youtube.com > Customization > Basic info > Links. TikTok shows a clickable bio link only on a business account or after 1,000 followers.
5. Make the digital products on https://gumroad.com or https://payhip.com (both free, they take a cut per sale), then the main chat pastes the URLs into `site/config.json`.
