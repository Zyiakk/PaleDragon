"""Palette in linear RGB, metalness, roughness. Socket coordinates in the modelling pose (muzzle along +X, cm)."""
PALETTE = {
    'Lacquer': ((.91,.945,.98),.04,.23),
    'Silver': ((.76,.81,.88),.89,.21),
    'Ivory': ((.96,.79,.51),.09,.34),
    'Pewter': ((.19,.24,.31),.83,.31),
    'Onyx': ((.014,.021,.032),.36,.41),
    'Gold': ((.74,.44,.155),.77,.25),
    'Jade': ((.012,.29,.26),.34,.16),
}
ZONES = list(PALETTE)   # the seven material zones in slot order (Blender material index = position here)
SOCKETS = {'Muzzle':(47,0,4.7),'Shoulder':(-29.5,0,1.3),'Mag':(7,0,0),
           'Socket Flashlight':(28,0,.15)}
# Socket rotations (pitch, yaw, roll) as on the game's SM_Shotgun: the game attaches its flashlight with Snap to Target,
# so without yaw 90 the lamp pointed 90 degrees off the barrel (pd-test-3, 2026-12-23).
SOCKET_ROT = {'Socket Flashlight':(0,90,270),'Muzzle':(0,90,0)}


# Break action (spec internal design notes): every loft starting at or beyond BARREL_X
# (barrels, rib, bead, fore-end and its trims) is the barrel group, exported as SM_PD_Barrels with its origin at HINGE (the pin at
# the receiver's lower front); opening turns it muzzle down by up to OPEN_DEG about the modelling Y axis.
BARREL_X = 13.48
HINGE = (13.6, 0.0, 0.6)
OPEN_DEG = 50.0
# the chambers: breech face centres of both barrels (modelling pose); "R" is the weapon's right (game -X = modelling -Y)
CHAMBERS = {'ChamberR': (13.5, -1.52, 4.72), 'ChamberL': (13.5, 1.52, 4.72)}
# the shell SM_PD_Shell (12 gauge, own model): origin at the middle of its head (rim face), axis along modelling +X
SHELL_LEN, SHELL_R, SHELL_RIM_R, SHELL_HEAD_LEN = 6.5, 0.98, 1.1, 1.3
# sockets of SM_PD_Barrels (relative to HINGE, modelling pose): the chambers and the lamp (it rides on the fore-end)
BARREL_SOCKETS = {**CHAMBERS, 'Socket Flashlight': SOCKETS['Socket Flashlight']}
SOCKETS['Hinge'] = HINGE


def barrel_local(point):
    """A modelling-pose point relative to the hinge (SM_PD_Barrels' own frame before the game turn)."""
    return tuple(a - b for a, b in zip(point, HINGE))


def game_space(point):
    """The cooked mesh is turned like the game's shotgun: modelling +X becomes Unreal +Y. The export turns the mesh -90 deg about Z
    (Blender (y, -x, z)) and the FBX import negates Y, so Unreal = (y, x, z). (Before 2026-12-27 this said (-y, x, z); every socket
    then lay on y = 0, so nothing moved.)"""
    x,y,z = point
    return (y,x,z)
