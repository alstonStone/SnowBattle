class_name Player
extends CharacterBody2D

enum State {IDLE, WALK, SLIDE,THROW}
const ACTION:= ["idle","walk","slide","throw"]

signal snowball_thrown(d:Direction.Dir, gp:Vector2)

@export var current_speed := 100.0
@export var walk_speed := 100.0
@export var slide_speed := 400.0
@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var slide_timer: Timer = $ActionTimers/SlideTimer
@onready var throw_timer: Timer = $ActionTimers/ThrowTimer
@onready var attack_point: Marker2D = $AttackPoint

var state: State = State.IDLE
var facing: Direction.Dir = Direction.Dir.S
var last_direction: Direction.Dir = Direction.Dir.S
var throw_vector: = Vector2.DOWN



func _physics_process(delta: float) -> void:
	var input_direction = Input.get_vector("move_left","move_right","move_up","move_down")
	move(input_direction)



func move(input_direction: Vector2) -> void:
	if state == State.WALK or state == State.IDLE:
		if Input.is_action_pressed("slide"):
			facing = Direction.from_vector(input_direction)
			last_direction = facing
			start_slide()
			return
		if Input.is_action_pressed("throw"):
			start_throw()
			return
		velocity = input_direction * current_speed
		if input_direction == Vector2.ZERO:
			state = State.IDLE
		else:
			state = State.WALK
			facing = Direction.from_vector(input_direction)
	else:
		velocity = Direction.to_vector(last_direction) * current_speed
	update_animation()
	move_and_slide()



func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])



func start_slide() -> void:
	state = State.SLIDE
	current_speed = slide_speed
	slide_timer.start()



func end_slide() -> void:
	current_speed = walk_speed
	state = State.IDLE



func start_throw() -> void:
	throw_vector = (get_global_mouse_position() - global_position).normalized()
	facing = Direction.from_vector(throw_vector)
	state = State.THROW
	current_speed = 0
	throw_timer.start()



func end_throw() -> void:
	throw_snowball()
	current_speed = walk_speed
	state = State.IDLE
	


func throw_snowball() -> void:
	snowball_thrown.emit(throw_vector,attack_point.global_position)
