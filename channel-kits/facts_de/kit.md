# Unglaubliche Fakten (facts_de)

Language: de. Upload rhythm: 2 Shorts pro Tag und ein langes Video pro Woche. Pipeline channel key: `facts_de`.

## Name
**Unglaubliche Fakten**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @UnglaublicheFaktenDE
- @UnglaublicheFaktenTaeglich
- @FaktenKurzErklaert

## Description (paste into Basic info > Description)
```
Spannende Fakten über Wissenschaft, Geschichte, Tiere und die Welt, in unter einer Minute.
Jeden Tag neue unglaubliche Fakten. Kurz, klar und geprüft.

Jeder Fakt wird vor der Veröffentlichung geprüft. Wenn etwas umstritten ist, sagt das Video es.
Jeden Tag ein neues Video. Abonniere, damit du das nächste nicht verpasst.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`"unglaubliche Fakten" Fakten "Wusstest du schon" Wissen "Wissenschaft und Natur"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Fakten über Weltall und Natur
- Fakten über den menschlichen Körper
- Fakten aus der Geschichte
- Fakten über Tiere und das Meer
- Fakten aus dem Alltag

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Welcher Fakt war neu für dich? Schreib es in die Kommentare, dann mache ich mehr davon. Abonniere für jeden Tag einen neuen Fakt.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Unglaubliche Fakten`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Unglaubliche Fakten`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/facts_de/avatar.png` as Picture. Upload `channel-kits/facts_de/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = de-DE if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language de-DE.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `facts_de` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
