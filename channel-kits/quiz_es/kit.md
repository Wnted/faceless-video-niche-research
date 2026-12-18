# Cerebro Quiz (quiz_es)

Language: es. Upload rhythm: 3 Shorts al día y un quiz largo cada domingo. Pipeline channel key: `quiz_es`.

## Name
**Cerebro Quiz**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @CerebroQuiz
- @CerebroQuizES
- @CerebroQuizDiario

## Description (paste into Basic info > Description)
```
Quizzes cortos de cultura general, geografía, ciencia, historia y banderas. ¿Cuántas aciertas antes de que acabe el tiempo?
Un quiz nuevo todos los días y un quiz largo cada domingo.

Todas las preguntas tienen una sola respuesta correcta y se revisan antes de publicarse.
Juega, compara tu resultado en los comentarios y suscríbete para el siguiente.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`quiz trivia "cultura general" "test de cultura general" "adivina la bandera"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Quiz de cultura general
- Quiz de banderas
- Quiz de geografía
- Quiz de ciencia
- Quizzes largos

## Pinned comment (post under the first video, then 3 dots > Pin)
```
¿Cuántas acertaste? Escribe tu resultado en los comentarios. Suscríbete para un quiz nuevo cada día.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Cerebro Quiz`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Cerebro Quiz`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/quiz_es/avatar.png` as Picture. Upload `channel-kits/quiz_es/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = es-419 if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language es-419.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `quiz_es` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
