extends Node2D


const SNOWBALL = preload("uid://dj0c43htrthvk")
var score: int = 0
@onready var score_component: ScoreComponent = $Player/ScoreComponent
@onready var game_over_pop_up_window: Control = $GameOverPopUpWindow
@onready var player: Player = $Player


func create_thrown_snowball(d: Vector2, gp: Vector2) -> void:
	var snowball = SNOWBALL.instantiate() as Snowball
	snowball.setup_snowball(d,gp)
	add_child(snowball)


func add_to_score(amount: int) -> void:
	score += amount
	score_component.update_score(score)
	


func _on_player_game_over() -> void:
	game_over_pop_up_window.visible = true
	game_over_pop_up_window.set_score(score)
	game_over_pop_up_window.global_position = player.global_position
	pass # Replace with function body.
