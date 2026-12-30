class_name SnowmanSpawner
extends Node2D

signal request_snowman_spawn(sm:Snowman)

const SNOWMAN = preload("uid://cvmovx8v5ln4p")
@export var player: Player

func spawn() -> void:
	var snowman: Snowman = SNOWMAN.instantiate() as Snowman
	snowman.global_position = self.global_position
	snowman.player = self.player
	#request_snowman_spawn.emit(snowman)
	add_child(snowman)
	
