# Cérebro Quiz (quiz_pt)

Language: pt. Upload rhythm: 3 Shorts por dia e um quiz longo todo domingo. Pipeline channel key: `quiz_pt`.

## Name
**Cérebro Quiz**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @CerebroQuizBR
- @CerebroQuiz
- @CerebroQuizDiario

## Description (paste into Basic info > Description)
```
Quizzes curtos de conhecimentos gerais, geografia, ciência, história e bandeiras. Quantas você acerta antes de o tempo acabar?
Um quiz novo todo dia e um quiz longo todo domingo.

Toda pergunta tem uma única resposta certa e é conferida antes de ir ao ar.
Jogue, compare seu resultado nos comentários e inscreva-se para o próximo.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`quiz "quiz de conhecimentos gerais" "perguntas e respostas" "adivinhe a bandeira" "teste seus conhecimentos"`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Quiz de conhecimentos gerais
- Quiz de bandeiras
- Quiz de geografia
- Quiz de ciência
- Quizzes longos

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Quantas você acertou? Conta o seu resultado nos comentários. Inscreva-se para um quiz novo todo dia.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Cérebro Quiz`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Cérebro Quiz`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/quiz_pt/avatar.png` as Picture. Upload `channel-kits/quiz_pt/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = pt-BR if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language pt-BR.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `quiz_pt` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
