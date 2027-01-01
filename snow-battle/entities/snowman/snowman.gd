class_name Snowman
extends CharacterBody2D

enum State {WALK,WINDMILL,SHOOT,DIE}
var state : State = State.WALK
const ACTION:= ["walk","windmill","shoot","die"]

signal killed(value: int)

@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var windmill_attack_range: Area2D = $AttackRanges/WindmillAttackRange
@onready var windmill_attack_time: Timer = $ActionTimers/WindmillAttackTime
@onready var attack_cooldown: Timer = $ActionTimers/AttackCooldown
@onready var attack_range_check: Timer = $ActionTimers/AttackRangeCheck
@onready var health_component: HealthComponent = $HealthComponent
@onready var spawn_audio: AudioStreamPlayer2D = $SFX/SpawnAudio
@onready var hit_audio: AudioStreamPlayer2D = $SFX/HitAudio
@onready var die_audio: AudioStreamPlayer2D = $SFX/DieAudio

@export var speed := 100.0
@export var walk_speed := 100
@export var windmill_move_speed := 400
@export var player: Player
@export var kill_reward: int = 10

var can_attack: bool = true
var moving_direction: Vector2
var facing: Direction.Dir = Direction.Dir.S
var max_health: int



func setup(_max_health: int, _global_position: Vector2, _player: Player) -> void:
	max_health = _max_health
	global_position = _global_position
	player = _player


func _ready() -> void:
	health_component.setup(max_health)
	spawn_audio.play()



func _physics_process(delta: float) -> void:
	if state != State.DIE:
		if state == State.WALK:
			moving_direction = Vector2.from_angle(global_position.angle_to_point(player.global_position))
			facing = Direction.from_vector(moving_direction)
		velocity = moving_direction * speed
		update_animation()
		move_and_slide()
	else:
		animation_player.play("die")


func update_animation() -> void:
	animation_player.play("%s_%s" % [ACTION[state], Direction.SUFFIX[facing]])



func attack() -> void:
	windmill_attack_range.get_overlapping_bodies()
	pass



func windmill_attack_start() -> void:
	state = State.WINDMILL
	can_attack = false
	speed = windmill_move_speed
	attack_cooldown.start(randf_range(3,4))#tryng a random time to make snowmen attack at different rates
	windmill_attack_time.start()



func windmill_attack_stop() -> void:
	state = State.WALK
	speed = walk_speed



func reset_attack_cooldown() -> void:
	can_attack = true



func check_attack_ranges() -> void:
	if can_attack:
		for p: Player in windmill_attack_range.get_overlapping_bodies():
			windmill_attack_start()



func take_damage(amount: int) -> void:
	health_component.take_damage(amount)
	if not health_component.is_alive():
		die()
		die_audio.play()
	else:
		hit_audio.play()
	
func die() -> void:
	killed.emit(kill_reward)
	stop_all_timers()
	speed = 0
	state = State.DIE
	

func stop_all_timers() -> void:
	windmill_attack_time.stop()
	attack_cooldown.stop()
	attack_range_check.stop()
	
