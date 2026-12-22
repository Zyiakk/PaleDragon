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
SOCKETS = {'Muzzle':(47,0,4.7),'Shoulder':(-29.5,0,1.3),'Mag':(7,0,0),
           'Socket Flashlight':(28,0,.15)}


def game_space(point):
    """The cooked mesh is turned like the game's shotgun: modelling +X becomes Unreal +Y."""
    x,y,z = point
    return (-y,x,z)
