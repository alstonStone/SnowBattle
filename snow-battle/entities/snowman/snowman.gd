class_name Snowman
extends CharacterBody2D

enum State {WALK,WINDMILL,SHOOT}
var state : State = State.WALK
const ACTION:= ["walk","windmill","shoot"]

@onready var animation_player: AnimationPlayer = $AnimationPlayer

@export var speed := 100.0
@export var player: Player 

var moving_direction: Vector2
var facing: Direction.Dir = Direction.Dir.S



func _physics_process(delta: float) -> void:
	moving_direction = Vector2.from_angle(global_position.angle_to_point(player.global_position))
	facing = Direction.from_vector(moving_direction)
	velocity = moving_direction * speed
	print(str(ACTION[state]))
	print(Direction.SUFFIX[facing])
	update_animation()
	move_and_slide()



func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])
