class_name Direction

enum Dir { E, SE, S, SW, W, NW, N, NE }

const SUFFIX: Array[StringName] = [
	&"e", &"se", &"s", &"sw", &"w", &"nw", &"n", &"ne"
]

static func from_vector(v: Vector2) -> Dir:
	var step := TAU / 8                      # 45 degrees, in radians
	var index := roundi(v.angle() / step)    # nearest direction, -4 to 4
	return wrapi(index, 0, 8) as Dir         # negatives become 4 to 7

static func to_vector(d: Dir) -> Vector2:
	var step := TAU / 8  
	return Vector2.from_angle(step*d)
