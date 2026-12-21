import json
import sys

import geo as g
from craft import chandelier
from details import details
from grounds import grounds
from footing import write_footing
from hinged import trim
from house import porch, roof, stair, structure
from pack import write
from spots import write_spots
from rooms import (
    bath,
    blue_room,
    dining,
    hall,
    kitchen,
    library,
    nursery,
    parlour,
)
from wings import wings

g.library = json.load(open("tools/cache/props.json"))
structure()
stair()
porch()
roof()
hall()
parlour()
library()
dining()
kitchen()
blue_room()
bath()
nursery()
wings()
chandelier(0, 4.72, 1.56, 2.28)
chandelier(9, 2.303, 4.46, 1.097)
grounds()
details()
trim()
write_footing()
write_spots("estate")
write(probes_only="--probes-only" in sys.argv)
