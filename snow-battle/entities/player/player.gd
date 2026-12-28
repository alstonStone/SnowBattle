class_name Player
extends CharacterBody2D

@export var speed: = 4000.0
var directions : Array[String] = [
	"east", "south_east", "south", "south_west",
	"west", "north_west", "north", "north_east",
]

@onready var number_of_directions:= directions.size()
var facing: String = "south"
@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

func _physics_process(delta: float) -> void:
	var input_direction = Input.get_vector("move_left","move_right","move_up","move_down")
	velocity = input_direction * speed
	move_and_slide()
	

	
	# Only update facing while there is input. Without this check the
	# character would snap to "east" every time the player stopped.
	if input_direction != Vector2.ZERO:
		facing = get_direction_name(input_direction)
		sprite.global_rotation = input_direction.angle() + (TAU/4)
		print(facing)





## Picture a pizza cut into 8 slices. Which slice does the vector point at?
func get_direction_name(direction: Vector2) -> String:
	# 1. The angle in radians: 0 is east, and it grows clockwise.
	var angle := direction.angle()

	# 2. Divide by the size of one slice, and round to the nearest slice.
	var slice := roundi(angle / (TAU / number_of_directions))

	# 3. angle() can be negative, so wrap the result into the range 0 to 7.
	slice = wrapi(slice, 0, number_of_directions)
	print(slice)
	return directions[slice]
