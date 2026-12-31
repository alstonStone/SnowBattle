class_name SnowmanSpawner
extends Node2D

signal snowman_killed(reward: int)

const SNOWMAN := preload("uid://cvmovx8v5ln4p")

@export var player: Player

var snowman_health: int = 3
var min_spawn_time: float = 5
var max_spawn_time: float = 10
@onready var spawn_timer: Timer = $SpawnTimer
@onready var spawn_location: Marker2D = $SpawnLocation



func _ready() -> void:
	rest_spawn_timer()
	pass



func spawn() -> void:
	var snowman: Snowman = SNOWMAN.instantiate() as Snowman
	snowman.setup(snowman_health,spawn_location.position,player)
	snowman.killed.connect(snowman_has_been_killed)
	add_child(snowman)
	rest_spawn_timer()



func get_random_spawn_time() -> float:
	return randf_range(min_spawn_time,max_spawn_time)


func rest_spawn_timer() -> void:
	spawn_timer.start(get_random_spawn_time())


func shrink_spawn_time() -> void:
	min_spawn_time -= 0.5
	max_spawn_time -= 0.5
	


func snowman_has_been_killed(reward: int) -> void:
	snowman_killed.emit(reward)
