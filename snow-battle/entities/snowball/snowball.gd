class_name Snowball
extends Area2D

enum State {THROWN}
const ACTION:= ["thrown"]

var state = State.THROWN
var facing: Direction.Dir = Direction.Dir.S
@export var speed:= 1000.0
var direction := Vector2.DOWN

@onready var animation_player: AnimationPlayer = $AnimationPlayer

func _ready() -> void:
	update_animation()

func _physics_process(delta: float) -> void:
	global_position += position * direction * delta

func setup_snowball(d: Direction.Dir,gp: Vector2) -> void:
	set_facing(d)
	global_position = gp
	direction = Direction.to_vector(facing)


func set_facing(d: Direction.Dir) -> void:
	facing = d

func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])
