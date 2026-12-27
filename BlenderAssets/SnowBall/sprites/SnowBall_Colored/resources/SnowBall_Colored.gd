extends AnimatedSprite2D
## Made by Studio Tools. Every render replaces this file, so keep your own code in your own scene.
## In your player's script, inside _physics_process():  $SnowBall_Colored.play_toward("Static Pose", velocity)
## Animations: Static Pose, SnowBallAction

const FACING: Array[StringName] = [&"S", &"SSE", &"SE", &"ESE", &"E", &"ENE", &"NE", &"NNE", &"N", &"NNW", &"NW", &"WNW", &"W", &"WSW", &"SW", &"SSW"]
## The tilted camera shows the floor this much flatter. Needed to turn a movement into the right direction.
const FLOOR_HEIGHT := 0.866025

var _facing := 0


## Plays an animation, turned toward a direction such as your character's velocity.
## Without a direction it keeps facing the way it did.
func play_toward(action: StringName, direction := Vector2.ZERO) -> void:
	var turning := is_playing() and animation == _full_name(action)
	if direction != Vector2.ZERO:
		var turn := atan2(direction.x, direction.y / FLOOR_HEIGHT) / TAU
		_facing = posmod(roundi(turn * FACING.size()), FACING.size())
	var wanted := _full_name(action)
	if wanted == animation and is_playing():
		return
	var step := frame
	var part := frame_progress
	play(wanted)
	if turning:                                 # turning around doesn't restart the step
		set_frame_and_progress(step, part)


func _full_name(action: StringName) -> StringName:
	return StringName("%s_%s" % [action, FACING[_facing]])
