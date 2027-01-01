extends Control



var score: int = 0
@onready var score_component: ScoreComponent = $ScoreComponent



func set_score(amount: int) -> void:
	score = amount
	score_component.update_score(score)


func _ready() -> void:
	score_component.update_score(score)
	
