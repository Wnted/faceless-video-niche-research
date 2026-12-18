# The Old Stoa (old_stoa)

Language: en. Upload rhythm: 3 Shorts a day, plus a longer video on weekends when ready. Pipeline channel key: `old_stoa`.

## Name
**The Old Stoa**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @TheOldStoa
- @TheOldStoaOfficial
- @OldStoaDaily

## Description (paste into Basic info > Description)
```
Stoic wisdom in short videos: Marcus Aurelius, Seneca and Epictetus applied to your day.
A new lesson every day on discipline, calm and a strong mind.

Quotes come from the authors' own works. This is practical philosophy, not therapy or medical advice.
Subscribe for a new lesson every day.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`stoicism "Marcus Aurelius" Seneca Epictetus "daily stoic"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Stoic Wisdom
- Discipline and Mindset
- Marcus Aurelius
- Seneca
- Calm and Emotional Control

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Which Stoic quote do you live by? Share it below. Subscribe for a new lesson every day.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `The Old Stoa`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `The Old Stoa`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/old_stoa/avatar.png` as Picture. Upload `channel-kits/old_stoa/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = en-US if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language en-US.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `old_stoa` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
