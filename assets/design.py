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


def game_space(point):
    """The cooked mesh is turned like the game's shotgun: modelling +X becomes Unreal +Y."""
    x,y,z = point
    return (-y,x,z)
