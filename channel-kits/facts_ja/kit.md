# 毎日雑学 (facts_ja)

Language: ja. Upload rhythm: 毎日2本のショートと、週1本の長めの動画. Pipeline channel key: `facts_ja`.

## Name
**毎日雑学**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @MainichiZatsugaku
- @MainichiZatsugakuJP
- @ZatsugakuDaily

## Description (paste into Basic info > Description)
```
科学、歴史、動物、身の回りの不思議を1分以内で紹介する雑学チャンネルです。
毎日新しい雑学を投稿します。短くて、わかりやすくて、事実確認済みです。

すべての雑学は公開前に確認しています。諸説あるものは動画の中でそう伝えます。
毎日新しい動画を投稿します。チャンネル登録で次の雑学を見逃しません。
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`雑学 豆知識 トリビア 知らなかった 科学と自然`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- 宇宙と自然の雑学
- 人体の雑学
- 歴史の雑学
- 動物と海の雑学
- 身の回りの雑学

## Pinned comment (post under the first video, then 3 dots > Pin)
```
知らなかった雑学はありましたか？コメントで教えてください。似た雑学をもっと作ります。毎日新しい雑学を投稿しているので、チャンネル登録もお願いします。
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `毎日雑学`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `毎日雑学`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/facts_ja/avatar.png` as Picture. Upload `channel-kits/facts_ja/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = ja-JP if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language ja-JP.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `facts_ja` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
