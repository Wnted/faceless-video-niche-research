"""What TikTok covers of a 1080 x 1920 video on a phone. The one place for these numbers: every phone video (quizzes, 3D) takes them from here.

Source: measured on a real phone 24 December 2026 (an iPhone with a 1170 x 2532 screen, own video open in the app). The app scales the video to the
height above its bottom bar and cuts off the sides: scale 1.1885, x = (screen_x + 56.6) / 1.1885, y = screen_y / 1.1885. Checked on the same words and
flags in the video and on the screen (they agree within 1 px). One phone, one app version: a wider phone cuts off less at the sides.
Every rectangle is (x0, y0, x1, y1) in video pixels. src/phone_check.py draws them over a video and refuses one that puts something there.
"""
W, H = 1080, 1920
CX = 540                                   # the middle of the picture on the phone as well: both sides lose the same
CROP = 48                                  # cut off on the left and on the right
TOP = 220                                  # clock, back arrow and search field end here
COLUMN = (890, 815, 1080, 1580)            # profile picture, like, comment, save, share
BOTTOM = 1580                              # name, caption and boost line start here

COVERED = {
    "left edge (cut off)": (0, 0, CROP, H),
    "right edge (cut off)": (W - CROP, 0, W, H),
    "clock and search field": (0, 0, W, TOP),
    "icon column": COLUMN,
    "name and caption": (0, BOTTOM, W, H),
}

# What is left, with a little air. WIDE is above the icon column; NARROW is beside it and as far from the left edge as from the icons,
# so that everything can stand on CX.
Y0, Y1 = 230, 1570
WIDE = (54, Y0, 1026, COLUMN[1] - 5)       # 972 x 580
NARROW = (196, COLUMN[1], 884, Y1)         # 688 x 755

# the app's own things, for drawing the phone over a frame
APP = {
    "status": (110, 46, 966, 84), "search": (170, 129, 992, 220), "picture": (900, 820, 1011, 932), "like": (918, 1022, 992, 1090),
    "comment": (919, 1186, 991, 1258), "save": (928, 1356, 982, 1418), "share": (926, 1548, 984, 1562), "name": (79, 1600, 356, 1634),
    "caption": (79, 1672, 750, 1756), "boost": (0, 1784, 1080, 1920),
}
