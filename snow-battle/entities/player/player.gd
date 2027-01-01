class_name Player
extends CharacterBody2D

enum State {IDLE, WALK, SLIDE,THROW,DIE}
const ACTION:= ["idle","walk","slide","throw","die"]

signal snowball_thrown(d:Direction.Dir, gp:Vector2)
signal game_over

@export var max_health: int = 3
@export var current_speed := 100.0
@export var walk_speed := 200.0
@export var slide_speed := 400.0
@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var slide_timer: Timer = $ActionTimers/SlideTimer
@onready var throw_timer: Timer = $ActionTimers/ThrowTimer
@onready var hurt_cooldown: Timer = $ActionTimers/HurtCooldown
@onready var attack_point: Marker2D = $AttackPoint
@onready var health_component: HealthComponent = $HealthComponent
@onready var player_hitbox: Area2D = $PlayerHitbox
@onready var hurt_audio: AudioStreamPlayer2D = $SFX/HurtAudio
@onready var die_audio: AudioStreamPlayer2D = $SFX/DieAudio
@onready var slide_audio: AudioStreamPlayer2D = $SFX/SlideAudio
@onready var throw_audio: AudioStreamPlayer2D = $SFX/ThrowAudio

var state: State = State.IDLE
var facing: Direction.Dir = Direction.Dir.S
var last_direction: Direction.Dir = Direction.Dir.S
var throw_vector: = Vector2.DOWN
var can_be_hurt: bool = true


func _ready() -> void:
	health_component.setup(max_health)


func _physics_process(delta: float) -> void:
	if state != State.DIE:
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
	slide_audio.play()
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
	throw_audio.play()
	current_speed = walk_speed
	state = State.IDLE
	


func throw_snowball() -> void:
	snowball_thrown.emit(throw_vector,attack_point.global_position)

func enable_hurtbox() -> void:
	can_be_hurt = true
	player_hitbox.set_deferred("monitoring",true)

func disable_hurtbox() -> void:
	player_hitbox.set_deferred("monitoring",false)

func _on_player_hitbox_body_entered(body: Node2D) -> void:
	if can_be_hurt:
		if body is Snowman:
			disable_hurtbox()
			health_component.take_damage(1)
			hurt_audio.play()
			if health_component.is_alive():
				hurt_cooldown.start()
			else:
				die()



func die() -> void:
	stop_all_timers()
	die_audio.play()
	state = State.DIE
	current_speed = 0
	animation_player.play("die")


func stop_all_timers() -> void:
	slide_timer.stop()
	throw_timer.stop()
	hurt_cooldown.stop()

func end_the_game() -> void:
	self.visible = false
	game_over.emit()
