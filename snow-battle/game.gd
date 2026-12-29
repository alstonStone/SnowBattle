extends Node2D


const SNOWBALL = preload("uid://dj0c43htrthvk")


func create_thrown_snowball(d: Direction.Dir, gp: Vector2) -> void:
	var snowball = SNOWBALL.instantiate() as Snowball
	snowball.setup_snowball(d,gp)
	add_child(snowball)
