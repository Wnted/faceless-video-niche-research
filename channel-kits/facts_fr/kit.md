# Faits Incroyables (facts_fr)

Language: fr. Upload rhythm: 2 Shorts par jour et une vidéo longue par semaine. Pipeline channel key: `facts_fr`.

## Name
**Faits Incroyables**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @FaitsIncroyablesFR
- @FaitsIncroyablesDuJour
- @FaitsIncroyablesCourts

## Description (paste into Basic info > Description)
```
Des anecdotes sur la science, l'histoire, les animaux et le monde, en moins d'une minute.
De nouveaux faits incroyables chaque jour. Courts, clairs et vérifiés.

Chaque fait est vérifié avant d'être publié. Quand un point est discuté, la vidéo le dit.
Nouvelle vidéo chaque jour. Abonne-toi pour ne pas rater la prochaine.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`"faits incroyables" anecdotes "le saviez-vous" "faits insolites" "science et nature"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Faits sur l'espace et la nature
- Faits sur le corps humain
- Faits d'histoire
- Faits sur les animaux et l'océan
- Faits du quotidien

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Quel fait ne connaissais-tu pas ? Dis-le en commentaire et j'en ferai d'autres comme celui-ci. Abonne-toi pour un nouveau fait chaque jour.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Faits Incroyables`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Faits Incroyables`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/facts_fr/avatar.png` as Picture. Upload `channel-kits/facts_fr/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = fr-FR if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language fr-FR.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `facts_fr` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
