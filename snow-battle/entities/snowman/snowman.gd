class_name Snowman
extends CharacterBody2D


@export var speed := 100.0
@export var player: Player 

var moving_direction: Vector2


func _physics_process(delta: float) -> void:
	moving_direction = Vector2.from_angle(global_position.angle_to_point(player.global_position))
	velocity = moving_direction * speed
	move_and_slide()
	pass
