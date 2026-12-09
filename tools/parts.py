"""The character split into parts (base coordinates). Composing every part at offset (0, 0) in DRAW_ORDER must give
back art/base.txt dot for dot — tools/build.py checks that before drawing any motion.

Reading of the design: hat, round head with a big blue lens (looking right), a neck, a torso with a dark panel and a
blue light, two big white shoulder pauldrons (the right one is nearer, so bigger), arms hanging beside the belt
(navy sleeve + light glove), two light thigh plates, navy shins, black shoes.
"""
from dotkit import Grid, mask_part, rows_span

HAT = mask_part(rows_span(0, 8, 0, 29))
HEAD = mask_part({**rows_span(9, 24, 0, 29), 25: [(10, 18)]})
NECK = mask_part(rows_span(26, 27, 12, 16))

# The torso is written out in full: the dots under the pauldrons are hidden in the base art and drawn here by hand so a
# pauldron can move without leaving a hole.
TORSO = Grid.from_text('''
##############.
############k#.
#b#iiiiiiii#k#.
#b#iiiiiiii#k#.
#b#iiiieiii#f#.
#b#iiiieiii#k#.
#b##########kk#
.#fffffffffff#.
.#bhhhhhhhhkk#.
.#############.
''', x0=7, y0=28)

LEGS = mask_part({38: [(8, 21)], 39: [(8, 21)], 40: [(7, 22)], 41: [(8, 21)], 42: [(8, 21)],
                  43: [(8, 21)], 44: [(8, 21)], 45: [(8, 21)], 46: [(5, 24)], 47: [(5, 24)], 48: [(5, 24)]})

ARM_L = mask_part({35: [(4, 8)], 36: [(4, 8)], 37: [(4, 8)], 38: [(4, 8)], 39: [(4, 8)], 40: [(4, 7)], 41: [(4, 8)]})
ARM_R = mask_part({35: [(20, 25)], 36: [(20, 25)], 37: [(20, 25)], 38: [(21, 25)], 39: [(21, 25)], 40: [(22, 25)],
                   41: [(21, 25)]})

PAULDRON_L = mask_part({26: [(5, 5)], 27: [(3, 7)], 28: [(2, 8)], 29: [(2, 8)], 30: [(1, 9)], 31: [(2, 8)],
                        32: [(2, 8)], 33: [(3, 7)], 34: [(5, 5)]})
PAULDRON_R = mask_part({25: [(24, 24)], 26: [(21, 27)], 27: [(20, 28)], 28: [(20, 28)], 29: [(20, 28)],
                        30: [(19, 29)], 31: [(20, 28)], 32: [(20, 28)], 33: [(20, 28)], 34: [(21, 27)], 35: [(24, 24)]})

DRAW_ORDER = ['legs', 'torso', 'arm_l', 'arm_r', 'neck', 'head', 'hat', 'pauldron_l', 'pauldron_r']
BASE_PARTS = {'legs': LEGS, 'torso': TORSO, 'arm_l': ARM_L, 'arm_r': ARM_R, 'neck': NECK, 'head': HEAD, 'hat': HAT,
              'pauldron_l': PAULDRON_L, 'pauldron_r': PAULDRON_R}

# Joints (base coordinates) the limb drawers hang from.
SHOULDER_L = (6, 35)     # top centre of the left sleeve, under the left pauldron
SHOULDER_R = (22, 35)    # top centre of the right sleeve, under the right pauldron
HIP_L = (11, 38)         # top of the left thigh plate (its tip)
HIP_R = (18, 38)
