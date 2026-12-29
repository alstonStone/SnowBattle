class_name Player
extends CharacterBody2D

enum State {IDLE, WALK, SLIDE,THROW}
const ACTION:= ["idle","walk","slide","throw"]

@export var current_speed := 100.0
@export var walk_speed := 100.0
@export var slide_speed := 400.0
@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var slide_timer: Timer = $ActionTimers/SlideTimer
@onready var throw_timer: Timer = $ActionTimers/ThrowTimer

var state: State = State.IDLE
var facing: Direction.Dir = Direction.Dir.S



func _physics_process(delta: float) -> void:
	var input_direction = Input.get_vector("move_left","move_right","move_up","move_down")
	move(input_direction)



func move(input_direction: Vector2) -> void:
	if state != State.SLIDE:
		velocity = input_direction * current_speed
		if input_direction == Vector2.ZERO:
			state = State.IDLE
		else:
			state = State.WALK
			facing = Direction.from_vector(input_direction)
			Direction.to_vector(facing)
		if Input.is_action_just_pressed("slide"):
			start_slide()
	else:
		velocity = Direction.to_vector(facing) * current_speed
	update_animation()
	move_and_slide()



func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])



func start_slide() -> void:
	current_speed = slide_speed
	state = State.SLIDE
	slide_timer.start()



func end_slide() -> void:
	current_speed = walk_speed
	state = State.IDLE



func start_throw() -> void:
	state = State.THROW
	throw_timer.start()



func end_throw() -> void:
	# shoot snowball in the direction facing
	state = State.IDLE
	
