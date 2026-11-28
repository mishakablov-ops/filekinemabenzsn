"""Voice for «Посчитаем вечера» (kanal-poschitaem): the same method and the same convincing BASE as «Канал без лица» v2
(projects/kanal-bez-lica/engine/voice_sections.py, mike 25.11: «диктор убедительнее»): Gemini 3.1 Flash TTS «Algenib», one
call per section with its own direction, takes a/b + fast e/f -> Whisper text check -> the fastest take that reads the
text right -> -16 LUFS -> glue -> tts.py --engine audio --tighten 0.25 -> voice.wav + words.json in the KINEMA project.

Runs on the PC (Replicate is not reachable from the cloud), with KINEMA's python, from the repo copy that holds both
projects:
    set KINEMA_RS=...\\KINEMA\\skills\\reel-studio & set REPLICATE_JOB=kanal-poschitaem
    python -I engine/voice_sections.py          (KANAL_PICK=s3=a,s5=e picks a take by ear)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "kanal-bez-lica" / "engine"))
import voice_sections as VB  # noqa: E402

VB.HERE = HERE
VB.PID = "kanal-poschitaem"
VB.CANON += [("shorts", "шортс"), ("шорц", "шортс"), ("тик-ток", "тикток")]
# no sums anywhere (mike 26.11 «не называй суммы»); «Кинема» is the product name, one word
VB.SECTIONS = [
    ("s1", "The hook: an intriguing invitation to count; a firm stress on 'вечеров', 'без лица' lands with a small smirk.",
     "Посчитаем, сколько вечеров съедает канал без лица."),
    ("s2", "Tired, knowing irony of someone who has lived it; 'тридцать вечеров' stressed and a little slower, the rest brisk.",
     "Ролик в день — это тридцать вечеров в месяц за монтажом."),
    ("s3", "The turn: upbeat and a bit amazed how simple it is; 'одну фразу' stressed; the four items listed quickly and "
           "lightly. 'Кинема' is a product name, read it as one word.",
     "С Кинема пишешь одну фразу, а ролик собирается сам: сценарий, голос, три-дэ, субтитры."),
    ("s4", "Relaxed and pleased, like a small magic trick: 'гуляешь' easy, 'уже готов' with a confident smile.",
     "Пока ты гуляешь, он уже готов."),
    ("s5", "Confident insider: 'везде' stressed; the three platforms listed briskly; the end a smart little conclusion.",
     "И подходит везде: ТикТок, Шортс, Клипы — любая вертикальная лента."),
    ("s6", "Generous and certain: 'любая тема' firm, the topics listed quickly, 'своего дела' lands with weight.",
     "Любая тема: факты, истории, юмор, реклама своего дела."),
    ("s7", "Warm and reassuring promise to a friend: 'один раз' stressed, 'сколько хочешь' free and easy.",
     "Настроим всё за тебя один раз, а дальше делаешь сколько хочешь."),
    ("s8", "Casual, said in passing to a friend, relaxed and quiet-confident, no pressure, no selling; "
           "the word 'чек' slightly marked as a quote.",
     "Кто напишет в комментах «чек», расскажу, с чего начать."),
]

if __name__ == "__main__":
    import os
    os.environ.setdefault("KANAL_TAKES_DIR", "takes")
    VB.main()
