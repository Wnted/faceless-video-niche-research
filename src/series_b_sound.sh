#!/bin/bash
# effects of the proof of team B: series_b_sound.sh voice.flac DIR  ->  DIR/b.wav (run it from the root of the repository)
S="python src/series_tools.py sound --voice $1"
$S --pictures 45,46 --fx "0.02:shiver:-20,0.42:zip_up:-13,0.52:creak:-17,1.00:whip:-10,1.07:squeak:-13,1.09:pat:-9,1.82:whip:-13,1.86:squeak:-19,2.10:slam:-15,2.12:whip:-11,2.36:whip:-15,2.62:splash:-13,2.90:splat:-19,3.08:blup:-8,3.14:bell:-17" --out $2/b1.wav
$S --pictures 60,61,62 --fx "0.00:whip:-15,0.03:bubbles:-19,0.40:whip:-13,0.80:thud:-9,0.83:splash:-21,0.95:bubbles:-15,1.63:creak:-21,1.95:fall:-20,2.38:low_blup:-13,3.41:switch:-9,3.43:boing:-13,3.75:register:-13,3.77:whip:-13,4.01:thud:-17,4.33:thud:-19" --out $2/b2.wav
ffmpeg -v error -y -i $2/b1.wav -i $2/b2.wav -filter_complex "concat=n=2:v=0:a=1" $2/b.wav; ffprobe -v error -show_entries format=duration -of csv=p=0 $2/b.wav
