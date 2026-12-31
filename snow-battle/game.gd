extends Node2D


const SNOWBALL = preload("uid://dj0c43htrthvk")
var score: int = 0
@onready var score_component: ScoreComponent = $Player/ScoreComponent


func create_thrown_snowball(d: Vector2, gp: Vector2) -> void:
	var snowball = SNOWBALL.instantiate() as Snowball
	snowball.setup_snowball(d,gp)
	add_child(snowball)


func add_to_score(amount: int) -> void:
	score += amount
	score_component.update_score(score)
	
