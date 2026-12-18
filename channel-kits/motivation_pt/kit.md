# Mente Estoica (motivation_pt)

Language: pt. Upload rhythm: 2 Shorts por dia. Pipeline channel key: `motivation_pt`.

## Name
**Mente Estoica**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
- @MenteEstoicaBR
- @MenteEstoica
- @EstoicismoDiarioBR

## Description (paste into Basic info > Description)
```
Sabedoria estoica em vídeos curtos: Marco Aurélio, Sêneca e Epicteto aplicados à sua vida de hoje.
Uma lição nova todo dia sobre disciplina, calma e força mental.

As citações vêm das obras dos autores. Isto é filosofia prática, não terapia nem aconselhamento médico.
Inscreva-se para uma lição nova todo dia.
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`estoicismo "Marco Aurélio" Sêneca Epicteto disciplina`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
- Sabedoria estoica
- Disciplina e mentalidade
- Marco Aurélio
- Sêneca
- Calma e controle emocional

## Pinned comment (post under the first video, then 3 dots > Pin)
```
Qual citação estoica te acompanha? Escreva nos comentários. Inscreva-se para uma lição nova todo dia.
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `Mente Estoica`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `Mente Estoica`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/motivation_pt/avatar.png` as Picture. Upload `channel-kits/motivation_pt/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = pt-BR if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language pt-BR.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `motivation_pt` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
