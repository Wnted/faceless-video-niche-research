# Estoicismo Diario (motivation_es)

Language: es. Upload rhythm: 2 Shorts al día. Pipeline channel key: `motivation_es`.

## Name
**Estoicismo Diario**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @EstoicismoDiario
- @EstoicismoDiarioES
- @MenteEstoicaDiaria

## Description (paste into Basic info > Description)
```
Sabiduría estoica en videos cortos: Marco Aurelio, Séneca y Epicteto aplicados a tu vida de hoy.
Una lección nueva cada día sobre disciplina, calma y fortaleza mental.

Las citas vienen de las obras de los autores. Esto es filosofía práctica, no terapia ni consejo médico.
Suscríbete para una lección nueva cada día.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`estoicismo "Marco Aurelio" Séneca Epicteto disciplina`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Sabiduría estoica
- Disciplina y mentalidad
- Marco Aurelio
- Séneca
- Calma y control emocional

## Pinned comment (post under the first video, then 3 dots > Pin)
```
¿Qué cita estoica te acompaña? Escríbela en los comentarios. Suscríbete para una lección nueva cada día.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Estoicismo Diario`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Estoicismo Diario`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/motivation_es/avatar.png` as Picture. Upload `channel-kits/motivation_es/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = es-419 if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language es-419.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `motivation_es` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
