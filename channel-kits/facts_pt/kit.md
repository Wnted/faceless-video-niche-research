# Fatos Incríveis (facts_pt)

Language: pt. Upload rhythm: 2 Shorts por dia e um vídeo longo por semana. Pipeline channel key: `facts_pt`.

## Name
**Fatos Incríveis**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @FatosIncriveisBR
- @FatosIncriveisDiarios
- @FatosIncriveisCurtos

## Description (paste into Basic info > Description)
```
Curiosidades sobre ciência, história, animais e o mundo, em menos de um minuto.
Fatos incríveis novos todos os dias. Curtos, claros e conferidos.

Cada fato é conferido antes de ir ao ar. Quando algo é discutível, o vídeo avisa.
Vídeo novo todo dia. Inscreva-se para não perder o próximo.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`curiosidades "fatos incríveis" "você sabia" "fatos curiosos" "ciência e natureza"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Curiosidades do espaço e da natureza
- Curiosidades do corpo humano
- Curiosidades de história
- Curiosidades de animais e do oceano
- Curiosidades do dia a dia

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Qual desses fatos você não conhecia? Conta nos comentários que eu faço mais assim. Inscreva-se para ver um fato novo todo dia.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Fatos Incríveis`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Fatos Incríveis`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/facts_pt/avatar.png` as Picture. Upload `channel-kits/facts_pt/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = pt-BR if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language pt-BR.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `facts_pt` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
