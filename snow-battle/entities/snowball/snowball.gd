class_name Snowball
extends Area2D

enum State {THROWN}
const ACTION:= ["thrown"]
var state = State.THROWN
var facing: Direction.Dir = Direction.Dir.S
var direction := Vector2.DOWN
@export var speed:= 400
@export var damage: int = 1
@onready var hit_audio: AudioStreamPlayer2D = $HitAudio

@onready var animation_player: AnimationPlayer = $AnimationPlayer

func _ready() -> void:
	update_animation()

func _physics_process(delta: float) -> void:
	position +=  direction * speed * delta

func setup_snowball(d: Vector2,gp: Vector2) -> void:
	direction = d.normalized()
	global_position = gp
	set_facing(Direction.from_vector(direction))
	
	


func set_facing(d: Direction.Dir) -> void:
	facing = d

func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])


func _on_body_entered(body: Node2D) -> void:
	if body is Snowman:
		hit_audio.play()
		body.take_damage(damage)
		animation_player.play("die")


func _on_screen_exited() -> void:
	queue_free()
