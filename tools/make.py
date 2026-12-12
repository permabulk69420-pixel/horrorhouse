import json

import geo as g
from details import details
from grounds import grounds
from house import chandelier, porch, roof, stair, structure
from pack import write
from rooms import (
    bath,
    blue_room,
    dining,
    hall,
    kitchen,
    library,
    nursery,
    parlour,
    study,
)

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
study()
chandelier(0, 4.418, 1.033, 2.59)
chandelier(6, 2.361, 2.91, 1.034)
grounds()
details()
write()
