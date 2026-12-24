import sys
sys.path.insert(0, "src")
import longform_quiz as LQ, pub_quiz as P
def broken(*a): raise RuntimeError("forced fault after the whole pub quiz was rendered")
P.check_file = broken
sys.argv = ["longform_quiz.py", "--out", "out", "--now", "2026-12-30T18:00"]
LQ.main()
