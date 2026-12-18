# Datos Increíbles (facts_es)

Language: es. Upload rhythm: 2 Shorts al día y un video largo a la semana. Pipeline channel key: `facts_es`.

## Name
**Datos Increíbles**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @DatosIncreiblesES
- @DatosIncreiblesDiarios
- @DatosIncreiblesCortos

## Description (paste into Basic info > Description)
```
Datos curiosos de ciencia, historia, animales y el mundo, en menos de un minuto.
Nuevos datos increíbles todos los días. Cortos, claros y comprobados.

Cada dato se revisa antes de publicarlo. Si algo es discutido, lo decimos en el video.
Sube un video nuevo cada día. Suscríbete para no perderte el siguiente.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`"datos curiosos" "datos increíbles" curiosidades "sabías que" "ciencia y naturaleza"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Datos curiosos del espacio y la naturaleza
- Datos curiosos del cuerpo humano
- Datos curiosos de historia
- Datos curiosos de animales y el océano
- Datos curiosos de cosas cotidianas

## Pinned comment (post under the first video, then 3 dots > Pin)
```
¿Cuál de estos datos no sabías? Cuéntamelo en los comentarios y haré más como este. Suscríbete para ver un dato nuevo cada día.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Datos Increíbles`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Datos Increíbles`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/facts_es/avatar.png` as Picture. Upload `channel-kits/facts_es/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = es-419 if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language es-419.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `facts_es` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
