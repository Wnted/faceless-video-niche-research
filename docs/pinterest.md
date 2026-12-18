# Pinterest video pins

Why: a Short's description link isn't clickable, but a pin's link is, and pins keep pulling search traffic for months.
Each pin = our finished vertical video + title + description + a clickable link (Amazon affiliate or the link-in-bio site).

## What runs

- `src/pinterest.py`: takes the newest *unpinned* GitHub release per channel (`facts-`, `facts_es-`, `motivation-` = The Old Stoa, `quiz-`),
  uploads the mp4 to Pinterest and creates a video pin. Pinned tags go to `state/pinterest_posted.json`, so nothing is pinned twice.
- `.github/workflows/pinterest-post.yml`: 3 runs a day (02:20, 14:50, 20:50 UTC, after the produce runs), one pin per channel per run.
  Skips with a notice until a login exists; skips a channel until its `PINTEREST_BOARD_<CH>` secret exists.
  Manual inputs: `channel`, `tag`, `dry_run`, `auth_code` (save login), `list_boards`.
- Link per channel: variable `PINTEREST_LINK_<CH>` > variable `LINK_IN_BIO_URL` > first URL of `AFFILIATE_<CH>` (today: the Amazon links with `bigbrainqui04-20`).
  An Amazon link adds the Associates disclosure line to the description.
- Board secret can be a board id or a plain name (`Fun Facts`): a name is found, or created as a public board.
- Trial-only error (Pinterest code 29) = warning + green run, nothing marked as pinned, so it retries after the upgrade.

Tested 2026-12-17: dry run against the real releases (picks `facts-20261217-1816`, builds title/description/Amazon link), no-login run skips with exit 0,
bad token fails loudly at `POST /v5/media` (401). A real pin needs Jacob's account (below).

## Research (API v5)

- **Video pin flow.** `POST /v5/media {"media_type":"video"}` returns `media_id`, `upload_url`, `upload_parameters`. Upload = multipart POST to `upload_url`
  with every upload parameter as a form field and the file as `file` (no bearer token). Poll `GET /v5/media/{id}` until `succeeded` (`registered`/`processing`/`failed`).
  Then `POST /v5/pins` with `board_id` and `media_source: {source_type: "video_id", media_id, cover_image_key_frame_time}`.
  Limits: title 100, description 800, link 2048, alt text 500 chars. [bundle.social guide](https://bundle.social/blog/pinterest-pin-api),
  [official Python client, MediaApi](https://github.com/pinterest/pinterest-python-generated-api-client/blob/main/docs/MediaApi.md),
  [PinMediaSourceVideoID fields](https://www.rubydoc.info/gems/pinterest_sdk/PinterestSdkClient/PinMediaSourceVideoID).
- **Business account + app.** Apps live at developers.pinterest.com and need a Pinterest business account. A new app gets **Trial** access after review.
- **Trial vs Standard (the blocker).** Trial pins are "visible only to their creator" (sandbox), and the sandbox **can't create video pins at all**.
  Standard access is needed for public pins; the upgrade needs a screen recording of the OAuth login + a live API action, submitted from My apps > Upgrade.
  Several 2026 forum threads report weeks of waiting. [Access tiers](https://developers.pinterest.com/docs/key-concepts/access-tiers/),
  [Sandbox](https://developers.pinterest.com/docs/developer-tools/sandbox/), [API FAQ](https://community.pinterest.biz/t/frequently-asked-questions-pinterest-api/2083).
- **Tokens.** Access token lasts 30 days. Refresh tokens rotate on every refresh (must save the new one), lifetime 60 to 365 days depending on source,
  so `pinterest.py` only refreshes when < 5 days are left, stores the new refresh token encrypted in `state/pinterest.enc` and warns 10 days before it dies.
  [n8n report](https://community.n8n.io/t/heads-up-pinterest-v5-rotates-the-refresh-token-on-every-refresh-the-silent-2-month-failure/314974).
- **Affiliate links: allowed.** Pinterest's own creator guide says to put the affiliate link as the pin's destination link and lists
  **Amazon Associates US** as a partner; be transparent about the commercial nature (we add a disclosure line). Some link shorteners are blocked, so use the plain Amazon URL.
  [Pinterest: affiliate link basics](https://create.pinterest.com/en-gb/blog/affiliate-marketing-link-basics/).
  Amazon wants every place you post links listed in Associates Central, so add the Pinterest profile there (step 8).

## Jacob steps

1. Create a free Pinterest **business** account (English, for facts + stoic): https://www.pinterest.com/business/create/
   (or switch an existing one in https://www.pinterest.com/settings/account-settings > Convert to a business account). Profile link = the link-in-bio site or the YouTube channel.
2. Create the app: https://developers.pinterest.com/apps/ > Connect app. Name `Big Brain Pins`, website = YouTube channel URL,
   purpose "post my own videos to my own boards". Wait for the Trial approval mail.
3. In the app settings add this **Redirect URI** exactly: `https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29`
4. Add 2 repo secrets (copy App ID and App secret key from the app page): https://github.com/Wnted/faceless-video-niche-research/settings/secrets/actions/new
   `PINTEREST_APP_ID`, `PINTEREST_APP_SECRET`.
5. Log in once: open
   `https://www.pinterest.com/oauth/?client_id=APP_ID&redirect_uri=https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29&response_type=code&scope=boards:read,boards:write,pins:read,pins:write,user_accounts:read&state=fvn`
   (put your App ID in place of `APP_ID`), click Allow, copy the `code=` value from the address bar, then run
   https://github.com/Wnted/faceless-video-niche-research/actions/workflows/pinterest-post.yml > Run workflow > paste it in `auth_code`. (Codes are one-time and expire fast.)
6. Add board secrets (same secrets page; a name is enough, the boards get created): `PINTEREST_BOARD_FACTS` = `Fun Facts`,
   `PINTEREST_BOARD_MOTIVATION` = `Stoic Wisdom`, optional `PINTEREST_BOARD_FACTS_ES` = `Datos Curiosos`, `PINTEREST_BOARD_QUIZ` = `Trivia Quiz`.
7. Ask for **Standard access** (pins stay invisible until then): record your screen doing step 5 plus a `list_boards` run of the workflow,
   then https://developers.pinterest.com/apps/ > Upgrade on the app card > upload the video.
8. Amazon Associates Central > account menu > Account Settings > "Edit Your Website and Mobile App List": add your Pinterest profile URL.
   https://affiliate-program.amazon.com/home/account
