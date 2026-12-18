"""Generate channel-kits/<ch>/{kit.md,banner.png,avatar.png}. Run: python channel-kits/make_channel_kits.py"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import render as R

STX = ((8, 8, 10), (45, 40, 35), (212, 175, 90))
# ch: name, icon, tagline, (bg top, bg bottom, accent), jp?
CH = {
 "facts_psych": dict(name="Psych Facts Daily", icon="Ψ", tag="Psychology facts about how your mind works", col=((30, 14, 70), (20, 100, 120), (255, 214, 90)), lang="en", hl="en-US",
   handles=["@PsychFactsDaily", "@PsychFactsDailyOfficial", "@DailyPsychFacts"], rhythm="3 Shorts a day, plus a longer video on weekends when ready",
   desc="Psychology facts that explain why you think, feel and act the way you do. Short, clear and checked against published research.\nNew psychology Shorts every day: habits, memory, emotions, body language and the human brain.",
   more="Every fact comes from published studies. Where a finding is still debated, the video says so.\nNew videos every day. Subscribe so you do not miss the next one.",
   kw=["psychology facts", "human mind", "brain facts", "behavior", "cognitive bias"], pl=["Psychology of Habits", "Memory and the Brain", "Emotions and Behavior", "Social Psychology", "Psychology Facts Compilations"],
   pin="Which of these psychology facts surprised you most? Tell me in the comments and I will cover it in more depth. New videos every day, subscribe so you do not miss one.",
   about="Psychology facts about how your mind works."),
 "facts_es": dict(name="Datos Increíbles", icon="?!", tag="Datos cortos, ciertos y sorprendentes cada día", col=((42, 15, 10), (140, 55, 30), (255, 122, 74)), lang="es", hl="es-419",
   handles=["@DatosIncreiblesES", "@DatosIncreiblesDiarios", "@DatosIncreiblesCortos"], rhythm="2 Shorts al día y un video largo a la semana",
   desc="Datos curiosos de ciencia, historia, animales y el mundo, en menos de un minuto.\nNuevos datos increíbles todos los días. Cortos, claros y comprobados.",
   more="Cada dato se revisa antes de publicarlo. Si algo es discutido, lo decimos en el video.\nSube un video nuevo cada día. Suscríbete para no perderte el siguiente.",
   kw=["datos curiosos", "datos increíbles", "curiosidades", "sabías que", "ciencia y naturaleza"], pl=["Datos curiosos del espacio y la naturaleza", "Datos curiosos del cuerpo humano", "Datos curiosos de historia", "Datos curiosos de animales y el océano", "Datos curiosos de cosas cotidianas"],
   pin="¿Cuál de estos datos no sabías? Cuéntamelo en los comentarios y haré más como este. Suscríbete para ver un dato nuevo cada día.",
   about="Datos cortos, ciertos y sorprendentes cada día."),
 "facts_pt": dict(name="Fatos Incríveis", icon="?!", tag="Fatos curtos, reais e surpreendentes todo dia", col=((6, 40, 25), (20, 120, 70), (255, 220, 60)), lang="pt", hl="pt-BR",
   handles=["@FatosIncriveisBR", "@FatosIncriveisDiarios", "@FatosIncriveisCurtos"], rhythm="2 Shorts por dia e um vídeo longo por semana",
   desc="Curiosidades sobre ciência, história, animais e o mundo, em menos de um minuto.\nFatos incríveis novos todos os dias. Curtos, claros e conferidos.",
   more="Cada fato é conferido antes de ir ao ar. Quando algo é discutível, o vídeo avisa.\nVídeo novo todo dia. Inscreva-se para não perder o próximo.",
   kw=["curiosidades", "fatos incríveis", "você sabia", "fatos curiosos", "ciência e natureza"], pl=["Curiosidades do espaço e da natureza", "Curiosidades do corpo humano", "Curiosidades de história", "Curiosidades de animais e do oceano", "Curiosidades do dia a dia"],
   pin="Qual desses fatos você não conhecia? Conta nos comentários que eu faço mais assim. Inscreva-se para ver um fato novo todo dia.",
   about="Fatos curtos, reais e surpreendentes todo dia."),
 "facts_fr": dict(name="Faits Incroyables", icon="?!", tag="Des faits courts, vrais et surprenants chaque jour", col=((10, 20, 60), (30, 70, 160), (255, 255, 255)), lang="fr", hl="fr-FR",
   handles=["@FaitsIncroyablesFR", "@FaitsIncroyablesDuJour", "@FaitsIncroyablesCourts"], rhythm="2 Shorts par jour et une vidéo longue par semaine",
   desc="Des anecdotes sur la science, l'histoire, les animaux et le monde, en moins d'une minute.\nDe nouveaux faits incroyables chaque jour. Courts, clairs et vérifiés.",
   more="Chaque fait est vérifié avant d'être publié. Quand un point est discuté, la vidéo le dit.\nNouvelle vidéo chaque jour. Abonne-toi pour ne pas rater la prochaine.",
   kw=["faits incroyables", "anecdotes", "le saviez-vous", "faits insolites", "science et nature"], pl=["Faits sur l'espace et la nature", "Faits sur le corps humain", "Faits d'histoire", "Faits sur les animaux et l'océan", "Faits du quotidien"],
   pin="Quel fait ne connaissais-tu pas ? Dis-le en commentaire et j'en ferai d'autres comme celui-ci. Abonne-toi pour un nouveau fait chaque jour.",
   about="Des faits courts, vrais et surprenants chaque jour."),
 "facts_de": dict(name="Unglaubliche Fakten", icon="?!", tag="Kurze, wahre und überraschende Fakten jeden Tag", col=((20, 20, 20), (110, 25, 25), (255, 200, 40)), lang="de", hl="de-DE",
   handles=["@UnglaublicheFaktenDE", "@UnglaublicheFaktenTaeglich", "@FaktenKurzErklaert"], rhythm="2 Shorts pro Tag und ein langes Video pro Woche",
   desc="Spannende Fakten über Wissenschaft, Geschichte, Tiere und die Welt, in unter einer Minute.\nJeden Tag neue unglaubliche Fakten. Kurz, klar und geprüft.",
   more="Jeder Fakt wird vor der Veröffentlichung geprüft. Wenn etwas umstritten ist, sagt das Video es.\nJeden Tag ein neues Video. Abonniere, damit du das nächste nicht verpasst.",
   kw=["unglaubliche Fakten", "Fakten", "Wusstest du schon", "Wissen", "Wissenschaft und Natur"], pl=["Fakten über Weltall und Natur", "Fakten über den menschlichen Körper", "Fakten aus der Geschichte", "Fakten über Tiere und das Meer", "Fakten aus dem Alltag"],
   pin="Welcher Fakt war neu für dich? Schreib es in die Kommentare, dann mache ich mehr davon. Abonniere für jeden Tag einen neuen Fakt.",
   about="Kurze, wahre und überraschende Fakten jeden Tag."),
 "facts_ja": dict(name="毎日雑学", icon="雑", tag="毎日ひとつ、誰かに話したくなる雑学", col=((20, 10, 40), (150, 20, 50), (255, 255, 255)), lang="ja", hl="ja-JP", jp=True,
   handles=["@MainichiZatsugaku", "@MainichiZatsugakuJP", "@ZatsugakuDaily"], rhythm="毎日2本のショートと、週1本の長めの動画",
   desc="科学、歴史、動物、身の回りの不思議を1分以内で紹介する雑学チャンネルです。\n毎日新しい雑学を投稿します。短くて、わかりやすくて、事実確認済みです。",
   more="すべての雑学は公開前に確認しています。諸説あるものは動画の中でそう伝えます。\n毎日新しい動画を投稿します。チャンネル登録で次の雑学を見逃しません。",
   kw=["雑学", "豆知識", "トリビア", "知らなかった", "科学と自然"], pl=["宇宙と自然の雑学", "人体の雑学", "歴史の雑学", "動物と海の雑学", "身の回りの雑学"],
   pin="知らなかった雑学はありましたか？コメントで教えてください。似た雑学をもっと作ります。毎日新しい雑学を投稿しているので、チャンネル登録もお願いします。",
   about="毎日ひとつ、誰かに話したくなる雑学。"),
 "quiz_es": dict(name="Cerebro Quiz", icon="CQ", tag="Un quiz nuevo cada día. ¿Cuántas aciertas?", col=((40, 20, 110), (120, 40, 200), (255, 220, 0)), lang="es", hl="es-419",
   handles=["@CerebroQuiz", "@CerebroQuizES", "@CerebroQuizDiario"], rhythm="3 Shorts al día y un quiz largo cada domingo",
   desc="Quizzes cortos de cultura general, geografía, ciencia, historia y banderas. ¿Cuántas aciertas antes de que acabe el tiempo?\nUn quiz nuevo todos los días y un quiz largo cada domingo.",
   more="Todas las preguntas tienen una sola respuesta correcta y se revisan antes de publicarse.\nJuega, compara tu resultado en los comentarios y suscríbete para el siguiente.",
   kw=["quiz", "trivia", "cultura general", "test de cultura general", "adivina la bandera"], pl=["Quiz de cultura general", "Quiz de banderas", "Quiz de geografía", "Quiz de ciencia", "Quizzes largos"],
   pin="¿Cuántas acertaste? Escribe tu resultado en los comentarios. Suscríbete para un quiz nuevo cada día.",
   about="Un quiz nuevo cada día. ¿Cuántas aciertas?"),
 "quiz_pt": dict(name="Cérebro Quiz", icon="CQ", tag="Um quiz novo todo dia. Quantas você acerta?", col=((40, 20, 110), (120, 40, 200), (255, 220, 0)), lang="pt", hl="pt-BR",
   handles=["@CerebroQuizBR", "@CerebroQuiz", "@CerebroQuizDiario"], rhythm="3 Shorts por dia e um quiz longo todo domingo",
   desc="Quizzes curtos de conhecimentos gerais, geografia, ciência, história e bandeiras. Quantas você acerta antes de o tempo acabar?\nUm quiz novo todo dia e um quiz longo todo domingo.",
   more="Toda pergunta tem uma única resposta certa e é conferida antes de ir ao ar.\nJogue, compare seu resultado nos comentários e inscreva-se para o próximo.",
   kw=["quiz", "quiz de conhecimentos gerais", "perguntas e respostas", "adivinhe a bandeira", "teste seus conhecimentos"], pl=["Quiz de conhecimentos gerais", "Quiz de bandeiras", "Quiz de geografia", "Quiz de ciência", "Quizzes longos"],
   pin="Quantas você acertou? Conta o seu resultado nos comentários. Inscreva-se para um quiz novo todo dia.",
   about="Um quiz novo todo dia. Quantas você acerta?"),
 "motivation_es": dict(name="Estoicismo Diario", icon="Σ", tag="Sabiduría estoica cada día · Marco Aurelio · Séneca · Epicteto", col=STX, lang="es", hl="es-419",
   handles=["@EstoicismoDiario", "@EstoicismoDiarioES", "@MenteEstoicaDiaria"], rhythm="2 Shorts al día",
   desc="Sabiduría estoica en videos cortos: Marco Aurelio, Séneca y Epicteto aplicados a tu vida de hoy.\nUna lección nueva cada día sobre disciplina, calma y fortaleza mental.",
   more="Las citas vienen de las obras de los autores. Esto es filosofía práctica, no terapia ni consejo médico.\nSuscríbete para una lección nueva cada día.",
   kw=["estoicismo", "Marco Aurelio", "Séneca", "Epicteto", "disciplina"], pl=["Sabiduría estoica", "Disciplina y mentalidad", "Marco Aurelio", "Séneca", "Calma y control emocional"],
   pin="¿Qué cita estoica te acompaña? Escríbela en los comentarios. Suscríbete para una lección nueva cada día.",
   about="Sabiduría estoica cada día."),
 "motivation_pt": dict(name="Mente Estoica", icon="Σ", tag="Sabedoria estoica todo dia · Marco Aurélio · Sêneca · Epicteto", col=STX, lang="pt", hl="pt-BR",
   handles=["@MenteEstoicaBR", "@MenteEstoica", "@EstoicismoDiarioBR"], rhythm="2 Shorts por dia",
   desc="Sabedoria estoica em vídeos curtos: Marco Aurélio, Sêneca e Epicteto aplicados à sua vida de hoje.\nUma lição nova todo dia sobre disciplina, calma e força mental.",
   more="As citações vêm das obras dos autores. Isto é filosofia prática, não terapia nem aconselhamento médico.\nInscreva-se para uma lição nova todo dia.",
   kw=["estoicismo", "Marco Aurélio", "Sêneca", "Epicteto", "disciplina"], pl=["Sabedoria estoica", "Disciplina e mentalidade", "Marco Aurélio", "Sêneca", "Calma e controle emocional"],
   pin="Qual citação estoica te acompanha? Escreva nos comentários. Inscreva-se para uma lição nova todo dia.",
   about="Sabedoria estoica todo dia."),
 "old_stoa": dict(name="The Old Stoa", icon="STOA", tag="Daily Stoic wisdom · Marcus Aurelius · Seneca · Epictetus", col=((20, 18, 16), (50, 44, 36), (201, 168, 106)), lang="en", hl="en-US",
   handles=["@TheOldStoa", "@TheOldStoaOfficial", "@OldStoaDaily"], rhythm="3 Shorts a day, plus a longer video on weekends when ready",
   desc="Stoic wisdom in short videos: Marcus Aurelius, Seneca and Epictetus applied to your day.\nA new lesson every day on discipline, calm and a strong mind.",
   more="Quotes come from the authors' own works. This is practical philosophy, not therapy or medical advice.\nSubscribe for a new lesson every day.",
   kw=["stoicism", "Marcus Aurelius", "Seneca", "Epictetus", "daily stoic"], pl=["Stoic Wisdom", "Discipline and Mindset", "Marcus Aurelius", "Seneca", "Calm and Emotional Control"],
   pin="Which Stoic quote do you live by? Share it below. Subscribe for a new lesson every day.",
   about="Daily Stoic wisdom."),
}
# Note: "Stoic Mindset" is taken by a big channel (docs/local-setup.md), so EN stoic stays "The Old Stoa" / @TheOldStoa.

def grad(size, top, bot):
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1); d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    return im

def fnt(c, size):
    return R.font("JP-Black", size) if c.get("jp") else R.font("Black", size)

def make_images(ch, c, out):
    top, bot, acc = c["col"]
    im = grad((800, 800), top, bot); d = ImageDraw.Draw(im)
    d.ellipse((60, 60, 740, 740), outline=acc, width=34)
    if ch == "old_stoa":  # temple: pediment + 3 columns + base
        d.polygon([(200, 330), (400, 170), (600, 330)], fill=acc)
        for x in (225, 345, 465):
            d.rectangle((x, 355, x + 110, 560), fill=acc)
        d.rectangle((205, 580, 595, 630), fill=acc)
    else:
        s = (330 if c.get("jp") else 420) if len(c["icon"]) == 1 else 300
        d.text((400, 410), c["icon"], font=fnt(c, s), fill=(255, 255, 255), anchor="mm", stroke_width=14, stroke_fill=(0, 0, 0))
    im.save(out / "avatar.png")
    b = grad((2560, 1440), top, bot); d = ImageDraw.Draw(b)
    # subtle accent bars outside the safe area
    d.rectangle((0, 0, 2560, 24), fill=acc); d.rectangle((0, 1416, 2560, 1440), fill=acc)
    f, lines = R.wrap(d, c["name"], "JP-Black" if c.get("jp") else "Black", 190, 1480, 1)
    ny = 720 - 150
    R.center_text(d, lines, f, 1280, ny, acc, stroke=8, stroke_fill=(0, 0, 0))
    f2, l2 = R.wrap(d, c["tag"], "JP-Black" if c.get("jp") else "Black", 64, 1480, 1, min_size=30)
    R.center_text(d, l2, f2, 1280, ny + f.size * 1.2 + 20, (255, 255, 255), stroke=4, stroke_fill=(0, 0, 0))
    b.save(out / "banner.png")

def kit(ch, c):
    h = c["handles"]
    L = lambda xs: "\n".join(f"- {x}" for x in xs)
    return f"""# {c['name']} ({ch})

Language: {c['lang']}. Upload rhythm: {c['rhythm']}. Pipeline channel key: `{ch}`.

## Name
**{c['name']}**

## Handle options (try in this order, first free one wins; YouTube allows 3 to 30 letters, digits, `_` `-` `.`)
{L(h)}

## Description (paste into Basic info > Description)
```
{c['desc']}

{c['more']}
```
Do not add income, subscriber or "verified" claims.

## Channel keywords (Basic info > Keywords, space separated, multi word in quotes)
`{' '.join(chr(34)+k+chr(34) if ' ' in k else k for k in c['kw'])}`

## Playlists (create in Studio > Content > Playlists > New playlist; the pipeline also creates them by title)
{L(c['pl'])}

## Pinned comment (post under the first video, then 3 dots > Pin)
```
{c['pin']}
```

## YouTube Studio steps
1. Create the channel: https://www.youtube.com/channel_switcher > Create a new channel > name `{c['name']}`. Use the same Google account as the other channels. Phone verify at https://www.youtube.com/verify if it asks.
2. Open https://studio.youtube.com, switch to this channel (avatar top right), then Customization (left menu).
3. **Profile** tab: Name = `{c['name']}`. Handle = first free option above (type it, wait for the green check). Upload `channel-kits/{ch}/avatar.png` as Picture. Upload `channel-kits/{ch}/banner.png` as Banner image (crop box shows the safe area, keep it as is, then Done > Publish).
4. **Basic info** tab: Language = {c['hl']} if shown. Description = paste the block above. Keywords = paste the line above. Country = your own. Contact email = leave empty or your own, never publish one you do not want public.
5. **Branding** tab = same as step 3 (Picture, Banner image). Leave Video watermark for later.
6. Settings (gear, left bottom) > Channel > Basic info: Country, Keywords again if empty. Upload defaults: Visibility Public, Category Education, Language {c['hl']}.
7. Content > Playlists > New playlist for each playlist name above (optional, the pipeline creates them after the first uploads).
8. After the first video is up, add the pinned comment above.
9. Run the `youtube-auth` workflow for channel `{ch}` (1st run empty code, open the link in the run summary, sign in as this channel, copy the `http://localhost/?code=...` address, 2nd run with it). Then add the handle to `site/config.json`.
"""

if __name__ == "__main__":
    for ch, c in CH.items():
        out = ROOT / "channel-kits" / ch; out.mkdir(parents=True, exist_ok=True)
        make_images(ch, c, out)
        (out / "kit.md").write_text(kit(ch, c), encoding="utf-8")
    print("ok", len(CH))
